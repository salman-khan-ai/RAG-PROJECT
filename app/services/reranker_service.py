
from functools import lru_cache
from threading import Lock
import math

from sentence_transformers import CrossEncoder

from app.core.config import get_settings


_model = None
_model_lock = Lock()


def get_reranker() -> CrossEncoder:

    global _model

    if _model is None:

        with _model_lock:

            if _model is None:

                settings = get_settings()

                _model = CrossEncoder(
                    settings.reranker_model,
                    max_length=1024,
                )

    return _model


def rerank_chunks(
    question: str,
    candidates: list[dict],
    top_k: int = 5,
    min_relevance_score: float | None = None,
) -> list[dict]:

    if not candidates:
        return []

    if top_k < 1:
        raise ValueError("top_k must be positive")

    model = get_reranker()

    pairs = [
        (question, chunk["content"])
        for chunk in candidates
    ]

    raw_scores = model.predict(
        pairs,
        batch_size=16,
        show_progress_bar=False,
    )

    ranked_chunks = []

    for chunk, raw_score in zip(candidates, raw_scores):

        raw_score = float(raw_score)

        # Sigmoid maps the raw score to a 0-1 range.
        # This is NOT a calibrated probability.
        relevance_score = 1.0 / (
            1.0 + math.exp(-max(-50, min(50, raw_score)))
        )

        if (
            min_relevance_score is not None
            and relevance_score < min_relevance_score
        ):
            continue

        ranked_chunks.append({
            **chunk,
            "rerank_score": relevance_score,
        })

    ranked_chunks.sort(
        key=lambda item: item["rerank_score"],
        reverse=True,
    )

    return ranked_chunks[:top_k]
