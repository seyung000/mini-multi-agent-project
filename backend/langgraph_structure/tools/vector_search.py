from typing import List

from data_pipeline.common.connection import get_db_cursor
from data_pipeline.ingest.embedding import embed_query

from ..state import EvidenceItem


# 벡터 검색 대상 소스 타입 키워드 매핑
_DOC_TYPE_KEYWORDS = {
    "services": ["services"],
    "policies": ["policies"],
    "any": ["services", "policies"],
}


def _source_type_filter_sql(doc_type: str) -> tuple[str, list]:
    """
    source_type 필터 SQL 구성
    """
    d = (doc_type or "any").lower()
    source_types = _DOC_TYPE_KEYWORDS.get(d, _DOC_TYPE_KEYWORDS["any"])
    return " AND k.source_type = ANY(%s) ", [source_types]


def vector_search_chunks(query: str, top_k: int = 5, doc_type: str = "any") -> List[EvidenceItem]:
    qvec = embed_query(query)

    where_sql, where_params = _source_type_filter_sql(doc_type)

    sql = f"""
    SELECT
      k.source_id,
      k.title,
      1 AS page_start,
      1 AS page_end,
      k.content,
      1 - (k.embedding <=> %s::vector) AS score
    FROM knowledge_chunks k
    WHERE 1=1
    {where_sql}
    ORDER BY k.embedding <=> %s::vector
    LIMIT %s;
    """

    params = [qvec] + where_params + [qvec, top_k]

    with get_db_cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()

    out: List[EvidenceItem] = []
    for r in rows:
        out.append(
            {
                "source_path": str(r[0]),
                "title": r[1],
                "page_start": int(r[2]),
                "page_end": int(r[3]),
                "text": r[4],
                "score": float(r[5]),
            }
        )
    return out
