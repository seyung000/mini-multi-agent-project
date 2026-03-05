from typing import List, Optional, Sequence
from openai import OpenAI
from data_pipeline.common.config import EMBEDDING_DIM, EMBED_MODEL, OPENAI_API_KEY

_client: Optional[OpenAI] = None

def get_embedding_client() -> OpenAI:
    """
    OpenAI 임베딩 클라이언트를 생성/반환합니다.
    """
    global _client
    if _client is None:
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY가 설정되어 있지 않습니다.")
        _client = OpenAI(api_key=OPENAI_API_KEY)
    return _client


def embed_texts(
    texts: Sequence[str],
    model: str = EMBED_MODEL,
    batch_size: int = 100,
) -> List[List[float]]:
    """
    텍스트 목록을 임베딩 벡터 목록으로 변환합니다.
    """
    if not texts:
        return []

    client = get_embedding_client()
    vectors: List[List[float]] = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = client.embeddings.create(model=model, input=list(batch))
        for item in response.data:
            vector = list(item.embedding)
            if EMBEDDING_DIM and len(vector) != EMBEDDING_DIM:
                raise ValueError(
                    f"임베딩 차원 불일치: expected={EMBEDDING_DIM}, actual={len(vector)}"
                )
            vectors.append(vector)

    return vectors


def embed_query(text: str, model: str = EMBED_MODEL) -> List[float]:
    """
    단일 쿼리 텍스트를 임베딩 벡터로 변환합니다.
    """
    vectors = embed_texts([text], model=model, batch_size=1)
    return vectors[0]
