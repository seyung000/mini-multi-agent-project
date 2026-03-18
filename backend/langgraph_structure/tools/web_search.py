import os

from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv(override=True)


def web_search_node(state: dict) -> dict:
    # 웹 검색 실행
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not api_key:
        print("[DEBUG] web_search skipped: missing TAVILY_API_KEY")
        return {
            **state,
            "search_results": [],
        }

    client = TavilyClient(api_key=api_key)
    query = state.get("query") or state.get("translated_query") or state.get("question") or ""
    print(f"[DEBUG] web_search query={query!r}")

    response = client.search(
        query=query,
        max_results=3,
    )

    results = response.get("results", []) if isinstance(response, dict) else []
    print(f"[DEBUG] web_search results={len(results)}")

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
