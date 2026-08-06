from openai import OpenAI, RateLimitError, APIConnectionError, APITimeoutError
from config.constants import EMBEDDING_MODEL


def get_embedding(
    text: str, client: OpenAI, model: str = EMBEDDING_MODEL
) -> list[float]:

    return get_embeddings_batch([text], client, model)[0]


def get_embeddings_batch(
    texts: list[str], client: OpenAI, model: str = EMBEDDING_MODEL
) -> list[list[float]]:

    if not texts:
        return []
    try:
        response = client.embeddings.create(model=model, input=texts)
    except (RateLimitError, APITimeoutError, APIConnectionError) as e:
        raise RuntimeError(f"Failed to fetch embeddings: {e}") from e

    return [item.embedding for item in response.data]
