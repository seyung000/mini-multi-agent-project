import re
from datetime import date, timedelta
from typing import Dict, List

from data_pipeline.common.connection import get_db_cursor


TABLE_GROUP_SQL: Dict[str, str] = {
    "bookings": """
        SELECT b.booking_id, b.user_id, u.name, u.phone, u.email,
               b.slot_id, b.start_at, b.end_at,
               a.provider_id, p.provider_name, p.service_id, s.service_name,
               a.location_id, l.location_name
        FROM bookings b
        JOIN users u ON u.user_id = b.user_id
        JOIN availability a ON a.slot_id = b.slot_id
        JOIN providers p ON p.provider_id = a.provider_id
        JOIN services s ON s.service_id = p.service_id
        JOIN locations l ON l.location_id = a.location_id
        WHERE 1=1
        {where_sql}
        ORDER BY b.start_at DESC
        LIMIT %s
    """,
    "providers": """
        SELECT p.provider_id, p.provider_name, p.service_id, s.service_name,
               p.location_id, l.location_name
        FROM providers p
        JOIN services s ON s.service_id = p.service_id
        JOIN locations l ON l.location_id = p.location_id
        WHERE 1=1
        {where_sql}
        ORDER BY p.provider_id
        LIMIT %s
    """,
    "users": """
        SELECT user_id, name, phone, email
        FROM users
        WHERE 1=1
        {where_sql}
        ORDER BY user_id
        LIMIT %s
    """,
    "locations": """
        SELECT location_id, location_name, address, phone, open_hours
        FROM locations
        WHERE 1=1
        {where_sql}
        ORDER BY location_id
        LIMIT %s
    """,
}


def _extract_ids(q: str) -> tuple[list[str], list[str], list[str], list[str], list[str]]:
    provider_ids = re.findall(r"\bPRV\d{3}\b", q, flags=re.I)
    user_ids = re.findall(r"\bUSR[A-Z0-9]{4,}\b", q, flags=re.I)
    service_ids = re.findall(r"\bSVC\d{3}\b", q, flags=re.I)
    booking_ids = re.findall(r"\bBKG\d{6}\b", q, flags=re.I)
    location_ids = re.findall(r"\bLOC-[A-Z]{2,}\b", q, flags=re.I)
    return (
        [x.upper() for x in provider_ids],
        [x.upper() for x in user_ids],
        [x.upper() for x in service_ids],
        [x.upper() for x in booking_ids],
        [x.upper() for x in location_ids],
    )


# 가용 슬롯 필터 구성

def _build_availability_where(query: str) -> tuple[str, list[object]]:
    q = (query or "").strip()
    lower_q = q.lower()

    where_clauses = ["a.status = 'open'"]
    params: list[object] = []

    provider_ids, _, _, _, location_ids = _extract_ids(q)

    target_day: date | None = None
    if any(k in lower_q for k in ["tomorrow", "내일"]):
        target_day = date.today() + timedelta(days=1)
    elif any(k in lower_q for k in ["today", "오늘"]):
        target_day = date.today()

    if target_day:
        where_clauses.append("a.start_at::date = %s")
        params.append(target_day)

    if any(k in lower_q for k in ["afternoon", "오후"]):
        where_clauses.append("EXTRACT(HOUR FROM a.start_at) BETWEEN 12 AND 17")
    elif any(k in lower_q for k in ["morning", "오전"]):
        where_clauses.append("EXTRACT(HOUR FROM a.start_at) BETWEEN 6 AND 11")
    elif any(k in lower_q for k in ["evening", "night", "저녁", "밤"]):
        where_clauses.append("EXTRACT(HOUR FROM a.start_at) >= 18")

    if any(k in lower_q for k in ["gangnam", "강남", "loc-gn"]):
        where_clauses.append("a.location_id = %s")
        params.append("LOC-GN")
    elif any(k in lower_q for k in ["mapo", "마포", "loc-mp"]):
        where_clauses.append("a.location_id = %s")
        params.append("LOC-MP")
    elif location_ids:
        where_clauses.append("a.location_id = ANY(%s)")
        params.append(location_ids)

    if provider_ids:
        where_clauses.append("a.provider_id = ANY(%s)")
        params.append(provider_ids)

    if len(where_clauses) == 1:
        tokens = [t for t in re.split(r"[\s,./()\[\]{}:;!?]+", q) if len(t) >= 2]
        if not tokens:
            tokens = [q] if q else [""]
        token_clauses = []
        for token in tokens:
            token_clauses.append(
                "("
                "CAST(a.start_at AS TEXT) ILIKE %s OR "
                "COALESCE(a.slot_id, '') ILIKE %s OR "
                "COALESCE(p.provider_name, '') ILIKE %s OR "
                "COALESCE(l.location_name, '') ILIKE %s"
                ")"
            )
            like = f"%{token}%"
            params.extend([like, like, like, like])
        where_clauses.append("(" + " OR ".join(token_clauses) + ")")

    return " AND ".join(where_clauses), params


# 예약 내역 필터 구성

def _build_bookings_where(query: str) -> tuple[str, list[object]]:
    q = (query or "").strip()
    lower_q = q.lower()

    where_clauses: list[str] = []
    params: list[object] = []

    provider_ids, user_ids, service_ids, booking_ids, location_ids = _extract_ids(q)

    if booking_ids:
        where_clauses.append("b.booking_id = ANY(%s)")
        params.append(booking_ids)
    if user_ids:
        where_clauses.append("b.user_id = ANY(%s)")
        params.append(user_ids)
    if provider_ids:
        where_clauses.append("a.provider_id = ANY(%s)")
        params.append(provider_ids)
    if service_ids:
        where_clauses.append("p.service_id = ANY(%s)")
        params.append(service_ids)
    if location_ids:
        where_clauses.append("a.location_id = ANY(%s)")
        params.append(location_ids)

    if any(k in lower_q for k in ["gangnam", "강남", "loc-gn"]):
        where_clauses.append("a.location_id = %s")
        params.append("LOC-GN")
    elif any(k in lower_q for k in ["mapo", "마포", "loc-mp"]):
        where_clauses.append("a.location_id = %s")
        params.append("LOC-MP")

    if not where_clauses:
        where_clauses.append(
            "("
            "CAST(b.start_at AS TEXT) ILIKE %s OR "
            "COALESCE(u.name, '') ILIKE %s OR "
            "COALESCE(u.phone, '') ILIKE %s OR "
            "COALESCE(p.provider_name, '') ILIKE %s OR "
            "COALESCE(s.service_name, '') ILIKE %s OR "
            "COALESCE(l.location_name, '') ILIKE %s"
            ")"
        )
        like = f"%{q}%"
        params.extend([like, like, like, like, like, like])

    return " AND ".join(where_clauses), params


# 제공자/사용자/지점 필터 구성

def _build_common_like_where(query: str, cols: list[str]) -> tuple[str, list[object]]:
    q = (query or "").strip()
    tokens = [t for t in re.split(r"[\s,./()\[\]{}:;!?]+", q) if len(t) >= 2]
    if not tokens:
        tokens = [q] if q else [""]

    clauses: list[str] = []
    params: list[object] = []
    for token in tokens:
        token_clause = "(" + " OR ".join([f"COALESCE({c}, '') ILIKE %s" for c in cols]) + ")"
        clauses.append(token_clause)
        like = f"%{token}%"
        params.extend([like for _ in cols])

    clause = "(" + " OR ".join(clauses) + ")"
    return clause, params


# 가용 슬롯 검색 실행

def _search_availability(query: str, top_k: int) -> List[dict]:
    where_sql, params = _build_availability_where(query)
    sql = f"""
        SELECT a.slot_id, a.provider_id, p.provider_name, p.service_id, s.service_name,
               a.location_id, l.location_name, a.start_at, a.end_at, a.status
        FROM availability a
        LEFT JOIN providers p ON p.provider_id = a.provider_id
        LEFT JOIN services s ON s.service_id = p.service_id
        LEFT JOIN locations l ON l.location_id = a.location_id
        WHERE {where_sql}
        ORDER BY a.start_at ASC
        LIMIT %s
    """
    params.append(top_k)

    with get_db_cursor() as cur:
        cur.execute(sql, tuple(params))
        columns = [desc[0] for desc in cur.description]
        rows = cur.fetchall()
    return [dict(zip(columns, row)) for row in rows]


# 라우터가 선택한 table_group만 조회

def sql_search_rows(query: str, table_group: str, top_k: int = 5) -> List[dict]:
    group = (table_group or "").lower()
    safe_k = max(1, min(int(top_k or 5), 20))

    if group == "availability":
        return _search_availability(query, safe_k)

    if group == "bookings":
        template = TABLE_GROUP_SQL["bookings"]
        where_sql, params = _build_bookings_where(query)
        sql = template.format(where_sql=f" AND {where_sql}")
    elif group == "providers":
        template = TABLE_GROUP_SQL["providers"]
        where_sql, params = _build_common_like_where(
            query,
            ["p.provider_name", "s.service_name", "l.location_name", "p.provider_id", "p.location_id", "p.service_id"],
        )
        sql = template.format(where_sql=f" AND {where_sql}")
    elif group == "users":
        template = TABLE_GROUP_SQL["users"]
        where_sql, params = _build_common_like_where(query, ["name", "phone", "email", "user_id"])
        sql = template.format(where_sql=f" AND {where_sql}")
    elif group == "locations":
        template = TABLE_GROUP_SQL["locations"]
        where_sql, params = _build_common_like_where(query, ["location_name", "address", "open_hours", "location_id"])
        sql = template.format(where_sql=f" AND {where_sql}")
    else:
        return []

    params.append(safe_k)

    with get_db_cursor() as cur:
        cur.execute(sql, tuple(params))
        columns = [desc[0] for desc in cur.description]
        rows = cur.fetchall()
    return [dict(zip(columns, row)) for row in rows]
