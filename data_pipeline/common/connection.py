from contextlib import contextmanager
from typing import Generator, Optional

import psycopg
from pgvector.psycopg import register_vector

from data_pipeline.common.config import POSTGRES_CONN_STR


def get_connection(autocommit: bool = False) -> psycopg.Connection:
    """
    config.POSTGRES_CONN_STR 값을 사용해 PostgreSQL 연결을 생성합니다.
    """
    conn = psycopg.connect(POSTGRES_CONN_STR)
    conn.autocommit = autocommit
    register_vector(conn)
    return conn


@contextmanager
def get_db_cursor(
    autocommit: bool = False,
) -> Generator[psycopg.Cursor, None, None]:
    """
    DB 연결과 커서의 lifecycle을 안전하게 관리하는 컨텍스트 매니저입니다.
    """
    with get_connection(autocommit=autocommit) as conn:
        with conn.cursor() as cur:
            yield cur


def execute(
    query: str,
    params: Optional[tuple] = None,
    *,
    fetch: bool = False,
    fetchone: bool = False,
) -> Optional[object]:
    """
    단일 SQL 쿼리를 실행합니다.

    - fetch=True: fetchall() 결과를 반환합니다.
    - fetchone=True: fetchone() 결과를 반환합니다.
    - 기본값: None을 반환합니다.
    """
    with get_db_cursor() as cur:
        cur.execute(query, params)
        if fetchone:
            return cur.fetchone()
        if fetch:
            return cur.fetchall()
        return None
