from __future__ import annotations

import re
from typing import Optional

import numpy as np
from rank_bm25 import BM25Okapi

from document_qa.chunking import chunk_text
from document_qa.config import BM25_MIN_SCORE, RETRIEVAL_TOP_K


def _tokenize(text: str) -> list[str]:
    # Alphanumeric tokens, lowercased — matches rank_bm25’s simple bag-of-words model.
    return re.findall(r"[a-z0-9]+", text.lower())


def _split_sentences(text: str) -> list[str]:
    if not text.strip():
        return []
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _pick_answer_from_top_chunks(question: str, top_chunks: list[str]) -> str:
    # Rank sentences by how many question words they share; keep the best one or two.
    q_tokens = set(_tokenize(question))
    scored: list[tuple[int, str]] = []
    seen: set[str] = set()

    for ch in top_chunks:
        for sent in _split_sentences(ch) or [ch]:
            s = sent.strip()
            if not s or s in seen:
                continue
            seen.add(s)
            ov = len(q_tokens & set(_tokenize(s)))
            scored.append((ov, s))

    scored.sort(key=lambda x: (-x[0], len(x[1])))
    if not scored:
        t0 = top_chunks[0]
        return t0[:400].strip() + ("…" if len(t0) > 400 else "")

    best_ov, best_sent = scored[0]
    if best_ov == 0:
        return best_sent

    picks = [best_sent]
    if len(scored) > 1 and scored[1][0] > 0:
        second = scored[1][1]
        if second != best_sent and len(second) < 400:
            picks.append(second)
    return " ".join(picks)


class ClassicDocumentQA:
    """Answers are excerpts from the loaded document only; retrieval is BM25 over chunked PDF text."""

    def __init__(self) -> None:
        self.chunks: list[str] = []
        self._tokenized: list[list[str]] = []
        self._bm25: Optional[BM25Okapi] = None
        self.source_name: Optional[str] = None

    def load_document_text(self, text: str, source_name: Optional[str] = None) -> int:
        self.source_name = source_name
        self.chunks = chunk_text(text)
        self._tokenized = [_tokenize(c) for c in self.chunks]
        # BM25Okapi scores question tokens against all chunks for retrieval.
        self._bm25 = BM25Okapi(self._tokenized) if self.chunks else None
        return len(self.chunks)

    def answer(self, question: str, top_k: int = RETRIEVAL_TOP_K) -> dict:
        # Returned "answer" is always text copied from top matching chunks, never generated from outside the PDF.
        q = question.strip()
        if not q:
            return {
                "answer": None,
                "chunk_indices": [],
                "message": "Please enter a question.",
            }
        if not self.chunks or self._bm25 is None:
            return {
                "answer": None,
                "chunk_indices": [],
                "message": "Upload a PDF with extractable text first.",
            }

        q_tokens = _tokenize(q)
        if not q_tokens:
            return {
                "answer": None,
                "chunk_indices": [],
                "message": "Question has no searchable words.",
            }

        scores = self._bm25.get_scores(q_tokens)
        max_s = float(np.max(scores)) if len(scores) else 0.0

        if max_s < BM25_MIN_SCORE:
            return {
                "answer": None,
                "chunk_indices": [],
                "bm25_max_score": max_s,
                "message": "Answer not found in document.",
            }

        # top_k comes from config (5): take at most that many chunks, or fewer if the PDF is short.
        n = min(top_k, len(self.chunks))
        top_docs = self._bm25.get_top_n(q_tokens, self.chunks, n=n)
        top_idx = np.argsort(-scores)[:n].astype(int).tolist()

        answer_text = _pick_answer_from_top_chunks(q, top_docs)

        return {
            "answer": answer_text,
            "bm25_score": float(scores[top_idx[0]]),
            "bm25_max_score": max_s,
            "chunk_indices": top_idx,
            "primary_chunk": top_idx[0],
            "top_chunks_plain": top_docs,
            "message": None,
        }
