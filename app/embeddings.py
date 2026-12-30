from functools import lru_cache

from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"
DIMENSIONS = 384  # how many numbers this model gives for each piece of text


@lru_cache
def get_model() -> TextEmbedding:
    return TextEmbedding(MODEL_NAME)


def embed_passages(texts: list[str]) -> list[list[float]]:
    return [vector.tolist() for vector in get_model().passage_embed(texts)]


def embed_question(question: str) -> list[float]:
    return next(iter(get_model().query_embed(question))).tolist()