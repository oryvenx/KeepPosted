from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"


@cache
def load_model() -> SentenceTransformer:
    """Load the embedding model once. The first time ever, this downloads it (about 90 MB)."""
    # Imported here because it takes seconds, and the API and the tests never need it.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Turn each text into a list of numbers that represents its meaning.

    Args:
        texts: The texts to convert.

    Returns:
        One list of 384 numbers per text, in the same order.
    """
    vectors: list[list[float]] = load_model().encode(texts).tolist()
    return vectors
