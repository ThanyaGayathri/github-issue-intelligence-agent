
from functools import lru_cache

from fastembed import TextEmbedding
from qdrant_client import QdrantClient

from config.settings import settings


@lru_cache(maxsize=1)
def get_embedder():
    """Reuse the embedding model across requests."""

    return TextEmbedding(
        model_name=settings.embedding_model
    )


@lru_cache(maxsize=1)
def get_qdrant_client():
    """Reuse the Qdrant client."""

    return QdrantClient(
        url=settings.qdrant_url,
        timeout=30,
    )


def retrieve_knowledge(
    question: str,
    top_k: int | None = None,
) -> list[dict]:

    """Retrieve relevant KPI knowledge."""

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    if top_k is None:
        top_k = settings.knowledge_top_k

    if top_k < 1:
        raise ValueError("top_k must be positive.")

    embedder = get_embedder()
    client = get_qdrant_client()

    # Convert user question into an embedding
    query_vector = next(
        embedder.query_embed(question)
    ).tolist()

    # Search Qdrant using vector similarity
    response = client.query_points(
        collection_name=settings.qdrant_collection,
        query=query_vector,
        limit=top_k,
        with_payload=True,
        with_vectors=False,
    )

    results = []

    for point in response.points:
        payload = point.payload or {}

        results.append({
            "title": payload.get("title"),
            "text": payload.get("text"),
            "source": payload.get("source"),
            "score": round(point.score, 4),
        })

    return results


def build_knowledge_context(
    question: str,
    top_k: int | None = None,
) -> str:

    """Format retrieved knowledge for the agent."""

    results = retrieve_knowledge(
        question,
        top_k
    )

    if not results:
        return "No relevant KPI definitions retrieved."

    context = []

    for result in results:
        context.append(
            f"Source: {result['source']}\n"
            f"Relevance score: {result['score']}\n"
            f"{result['text']}"
        )

    return "\n\n---\n\n".join(context)
