from typing import Any, Dict, List, NotRequired, TypedDict


class EvidenceItem(TypedDict):
    source_path: str
    title: str
    page_start: int
    page_end: int
    text: str
    score: float


class GraphState(TypedDict, total=False):
    question: str
    memory_summary: str
    src_lang: str
    translated_query: str
    answer: str

    # planner output
    action: str  # vector_search | sql_search | no_search | ask_clarify | user_register
    query: str
    top_k: int
    doc_type: str  # overview|schedule|risk|contract|site|any
    table_group: str  # availability|bookings|policies|providers|services|users|locations|none
    needs_retry: bool
    retry_query: str

    # tool results
    evidence: List[EvidenceItem]
    sql_rows: List[Dict[str, Any]]

    # control
    attempts: int
    max_attempts: int
