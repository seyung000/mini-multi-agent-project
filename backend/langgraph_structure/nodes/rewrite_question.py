from openai import OpenAI

client = OpenAI()


# 모호한 질문을 검색 가능한 형태로 재작성합니다.
def rewrite_question_node(state: dict) -> dict:
    query = state.get("translated_query") or state.get("question") or ""
    prompt = (
        "Rewrite the question to be specific and searchable in one sentence. "
        "Return only rewritten question.\n"
        f"Question: {query}"
    )

    rewritten = query
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You rewrite ambiguous user question into clear retrieval query."},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
            timeout=15,
        )
        rewritten = (resp.choices[0].message.content or "").strip() or query
    except Exception:
        pass

    # 재작성 후 기존 툴 선택 유지 또는 기본 SQL 검색 선택
    action = state.get("action") if state.get("action") in {"sql_search", "vector_search"} else "sql_search"

    return {
        **state,
        "query": rewritten,
        "action": action,
    }
