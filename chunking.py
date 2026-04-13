from document_qa.config import CHUNK_OVERLAP_WORDS, CHUNK_SIZE_WORDS


def chunk_text(
    text: str,
    words_per_chunk: int = CHUNK_SIZE_WORDS,
    overlap_words: int = CHUNK_OVERLAP_WORDS,
) -> list[str]:
    # Normalise whitespace, then step through the word list with overlap so context is not cut awkwardly.
    normalized = " ".join(text.split())
    if not normalized:
        return []
    words = normalized.split()
    if not words:
        return []
    step = max(1, words_per_chunk - overlap_words)
    chunks: list[str] = []
    start = 0
    n = len(words)
    while start < n:
        end = min(start + words_per_chunk, n)
        chunks.append(" ".join(words[start:end]))
        if end >= n:
            break
        start += step
    return chunks
