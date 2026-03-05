import hashlib
from pathlib import Path
from typing import Dict, List, Tuple

from pypdf import PdfReader

from data_pipeline.common.chunking import chunk_text
from data_pipeline.common.connection import get_db_cursor
from data_pipeline.ingest.embedding import embed_texts


def _sha256_of_file(file_path: str) -> str:
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def ingest_pdf(
    pdf_path: str,
    title: str | None = None,
    chunk_size: int = 1200,
    overlap: int = 150,
) -> Dict[str, int]:
    """
    PDF 파일을 읽어 chunk로 분할하고 임베딩을 생성하여
    documents / chunks 테이블에 저장합니다.
    """

    source_path = str(Path(pdf_path).resolve())
    doc_title = title or Path(pdf_path).stem
    sha256 = _sha256_of_file(source_path)

    reader = PdfReader(source_path)
    page_texts = [(page.extract_text() or "").strip() for page in reader.pages]

    chunk_rows: List[Tuple[int, int, str]] = []

    for page_idx, page_text in enumerate(page_texts, start=1):
        chunks = chunk_text(page_text, chunk_size=chunk_size, overlap=overlap)
        for chunk in chunks:
            chunk_rows.append((page_idx, page_idx, chunk))

    if not chunk_rows:
        return {"doc_id": 0, "chunks": 0}

    texts = [row[2] for row in chunk_rows]
    vectors = embed_texts(texts)

    with get_db_cursor() as cur:
        cur.execute(
            """
            INSERT INTO documents (source_path, title, sha256)
            VALUES (%s, %s, %s)
            ON CONFLICT (source_path)
            DO UPDATE SET
                title = EXCLUDED.title,
                sha256 = EXCLUDED.sha256,
                updated_at = NOW()
            RETURNING doc_id
            """,
            (source_path, doc_title, sha256),
        )

        doc_id = int(cur.fetchone()[0])

        cur.execute("DELETE FROM chunks WHERE doc_id = %s", (doc_id,))

        insert_rows = []
        for chunk_index, ((page_start, page_end, text), embedding) in enumerate(
            zip(chunk_rows, vectors)
        ):
            token_est = max(1, len(text) // 4)
            insert_rows.append(
                (
                    doc_id,
                    chunk_index,
                    page_start,
                    page_end,
                    text,
                    token_est,
                    embedding,
                )
            )

        cur.executemany(
            """
            INSERT INTO chunks (
                doc_id,
                chunk_index,
                page_start,
                page_end,
                text,
                token_est,
                embedding
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            insert_rows,
        )

    return {"doc_id": doc_id, "chunks": len(insert_rows)}
