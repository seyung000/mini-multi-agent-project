from typing import List


def chunk_text(text: str, chunk_size: int = 600, overlap: int = 150) -> List[str]:
    """
    긴 텍스트를 chunk로 분할합니다.
    """

    text = (text or "").strip()

    if not text:
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size는 1 이상이어야 합니다.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap은 0 이상, chunk_size 미만이어야 합니다.")

    chunks: List[str] = []

    start = 0
    step = chunk_size - overlap

    while start < len(text):
        end = min(start + chunk_size, len(text))
        piece = text[start:end].strip()

        if piece:
            chunks.append(piece)

        start += step

    return chunks