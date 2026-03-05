import hashlib
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd

from data_pipeline.common.chunking import chunk_text
from data_pipeline.common.connection import get_db_cursor
from data_pipeline.ingest.embedding import embed_texts


def _sha256_of_file(file_path: str) -> str:
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def ingest_excel(
    excel_path: str,
    title: str | None = None,
    chunk_size: int = 1200,
    overlap: int = 150,
) -> Dict[str, int]:
    """
    Excel 파일을 읽어 row 텍스트를 생성하고 chunk → embedding → DB 적재합니다.
    """

    source_path = str(Path(excel_path).resolve())
    doc_title = title or Path(excel_path).stem
    sha256 = _sha256_of_file(source_path)

    xls = pd.ExcelFile(source_path)
    rows: List[Tuple[str, str, str]] = []

    for sheet_name in xls.sheet_names:
        df = pd.read_excel(xls, sheet_name=sheet_name)

        for row_idx, row in df.iterrows():
            parts: List[str] = []

            for col, value in row.items():
                if pd.notna(value):
                    parts.append(f"{col}: {value}")

            text = " | ".join(parts).strip()

            if text:
                rows.append((sheet_name, str(row_idx + 1), text))

    chunk_rows: List[Tuple[int, int, str]] = []
    page_no = 1

    for sheet_name, row_no, row_text in rows:
        chunks = chunk_text(row_text, chunk_size, overlap)

        for chunk in chunks:
            prefixed = f"[sheet={sheet_name}, row={row_no}] {chunk}"
            chunk_rows.append((page_no, page_no, prefixed))
            page_no += 1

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
