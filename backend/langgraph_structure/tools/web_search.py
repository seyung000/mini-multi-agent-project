import os

from tavily import TavilyClient
from dotenv import load_dotenv
load_dotenv(override=True)


def web_search_node(state: dict) -> dict:
    # 웹 검색 실행
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not api_key:
        return {
            **state,
            "search_results": [],
        }

    client = TavilyClient(api_key=api_key)
    query = state.get("query") or state.get("translated_query") or state.get("question") or ""

    # 구글 도메인 우선 검색
    response = client.search(
        query=query,
        max_results=3,
    )

    results = response.get("results", []) if isinstance(response, dict) else []
    # if not results:
    #     # 결과 없을 때 도메인 제한 해제 재시도
    #     response = client.search(
    #         query=query,
    #         max_results=3,
    #     )
    #     results = response.get("results", []) if isinstance(response, dict) else []

    return {
        **state,
        "search_results": results,
    }


if __name__ == "__main__":
    # 테스트 실행
    test_state = {
        "query": "What is the capital of South Korea?",
    }
    result_state = web_search_node(test_state)
    print(result_state)