from ..tools.booking_register import register_booking_from_query
from ..tools.sql_search import sql_search_rows
from ..tools.user_register import register_user_from_query
from ..tools.vector_search import vector_search_chunks


def _evidence_sufficient(sql_rows: list, evidence: list) -> bool:
    """
    검색 증거 충분성 판단
    """
    return bool((sql_rows and len(sql_rows) > 0) or (evidence and len(evidence) > 0))


def retrieve_node(state: dict) -> dict:
    search_query = state.get("query") or state.get("translated_query") or state.get("question")

    evidence = []
    sql_rows = []

    action = state.get("action", "sql_search")
    table_group = state.get("table_group", "availability")
    top_k = state.get("top_k", 5)

    # 정책/서비스 설명 질의 벡터 검색 경로
    if action == "vector_search":
        evidence = vector_search_chunks(
            query=search_query,
            top_k=top_k,
            doc_type=table_group,
        )

    # 예약/가용 슬롯 질의 SQL 검색 경로
    if action == "sql_search":
        sql_rows = sql_search_rows(
            query=search_query,
            table_group=table_group,
            top_k=top_k,
        )

    # 회원 등록 경로
    if action == "user_register":
        register_result = register_user_from_query(search_query or "")
        return {
            **state,
            "sql_rows": [register_result],
            "answer": register_result.get("message"),
        }

    # 예약 생성 경로
    if action == "booking_register":
        booking_result = register_booking_from_query(search_query or "")
        return {
            **state,
            "sql_rows": [booking_result],
            "answer": booking_result.get("message"),
        }

    current_attempts = state.get("attempts", 0)
    max_attempts = state.get("max_attempts", 3)
    needs_retry_from_plan = state.get("needs_retry", False)

    should_retry = (
        not _evidence_sufficient(sql_rows, evidence)
        and needs_retry_from_plan
        and current_attempts < (max_attempts - 1)
    )

    update_data = {
        "evidence": evidence,
        "sql_rows": sql_rows,
        "attempts": current_attempts + 1 if should_retry else current_attempts,
    }

    if should_retry and state.get("retry_query"):
        update_data["query"] = state.get("retry_query")

    return {
        **state,
        **update_data,
    }
