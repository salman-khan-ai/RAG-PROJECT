
from pathlib import Path
from threading import Lock

from sentence_transformers import SentenceTransformer


BASE_DIR = Path(__file__).resolve().parent.parent

EMBEDDING_MODEL = BASE_DIR / "models" / "bge-m3"

EMBEDDING_DIMENSION = 1024
EMBEDDING_BATCH_SIZE = 32

_model = None
_model_lock = Lock()


def get_embedding_model() -> SentenceTransformer:
    """Load BGE-M3 once from the local model directory."""
    global _model

    if _model is None:
        with _model_lock:
            if _model is None:

                if not EMBEDDING_MODEL.exists():
                    raise FileNotFoundError(
                        f"Embedding model not found: {EMBEDDING_MODEL}"
                    )

                loaded_model = SentenceTransformer(
                    str(EMBEDDING_MODEL),
                    local_files_only=True,
                )

                dimension = loaded_model.get_sentence_embedding_dimension()

                if dimension != EMBEDDING_DIMENSION:
                    raise RuntimeError(
                        f"Expected {EMBEDDING_DIMENSION}-dimensional embeddings, "
                        f"but model returned {dimension}"
                    )

                _model = loaded_model

    return _model


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    if not texts:
        raise ValueError("No text provided for embedding")

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        batch_size=EMBEDDING_BATCH_SIZE,
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )

    if len(embeddings) != len(texts):
        raise RuntimeError("Embedding count does not match text count")

    if embeddings.shape[1] != EMBEDDING_DIMENSION:
        raise RuntimeError(
            f"Expected {EMBEDDING_DIMENSION} dimensions, "
            f"got {embeddings.shape[1]}"
        )

    return embeddings.tolist()
