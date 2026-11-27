
import re
import uuid
from pathlib import Path

from fastembed import TextEmbedding
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    PointIdsList,
)

from config.settings import settings


KNOWLEDGE_FILE = (
    Path(__file__).resolve().parent
    / "kpi_definitions.md"
)


def load_chunks():
    """Split Markdown into one chunk per KPI section."""

    content = KNOWLEDGE_FILE.read_text(
        encoding="utf-8"
    )

    sections = re.split(
        r"(?m)^##\s+",
        content
    )

    chunks = []

    for section in sections[1:]:
        lines = section.strip().splitlines()

        if not lines:
            continue

        title = lines[0].strip()
        body = "\n".join(lines[1:]).strip()

        if not body:
            continue

        chunks.append({
            "title": title,
            "text": f"{title}\n\n{body}",
            "source": KNOWLEDGE_FILE.name,
        })

    if not chunks:
        raise ValueError(
            "No knowledge chunks were found."
        )

    return chunks


def ingest_knowledge():
    print("=" * 60)
    print("GITHUB KPI KNOWLEDGE INGESTION")
    print("=" * 60)

    chunks = load_chunks()

    print(f"Source: {KNOWLEDGE_FILE.name}")
    print(f"Chunks created: {len(chunks)}")

    # Initialize embedding model
    embedder = TextEmbedding(
        model_name=settings.embedding_model
    )

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    # Generate embeddings
    embeddings = list(
        embedder.embed(texts)
    )

    dimension = len(embeddings[0])

    print(f"Embeddings generated: {len(embeddings)}")
    print(f"Embedding dimension: {dimension}")

    if dimension != settings.embedding_dimension:
        raise ValueError(
            "Embedding dimension mismatch."
        )

    client = QdrantClient(
        url=settings.qdrant_url,
        timeout=30,
    )

    collection = settings.qdrant_collection

    try:
        # Create collection if it does not exist
        if not client.collection_exists(collection):
            client.create_collection(
                collection_name=collection,
                vectors_config=VectorParams(
                    size=dimension,
                    distance=Distance.COSINE,
                ),
            )

            print(f"Collection created: {collection}")

        else:
            info = client.get_collection(collection)
            vector_config = info.config.params.vectors

            if (
                not isinstance(vector_config, VectorParams)
                or vector_config.size != dimension
                or vector_config.distance != Distance.COSINE
            ):
                raise ValueError(
                    "Existing collection has incompatible "
                    "vector configuration."
                )

            print(f"Collection exists: {collection}")

        points = []

        for chunk, embedding in zip(
            chunks,
            embeddings,
            strict=True,
        ):
            # Stable ID for each knowledge section
            point_id = str(
                uuid.uuid5(
                    uuid.NAMESPACE_URL,
                    f"{chunk['source']}:{chunk['title']}"
                )
            )

            points.append(
                PointStruct(
                    id=point_id,
                    vector=embedding.tolist(),
                    payload={
                        "title": chunk["title"],
                        "text": chunk["text"],
                        "source": chunk["source"],
                        "embedding_model": (
                            settings.embedding_model
                        ),
                    },
                )
            )

        # Insert or update knowledge
        client.upsert(
            collection_name=collection,
            points=points,
            wait=True,
        )

        # Remove sections deleted from the document
        current_ids = {
            str(point.id)
            for point in points
        }

        obsolete_ids = []
        offset = None

        while True:
            records, offset = client.scroll(
                collection_name=collection,
                limit=100,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )

            for record in records:
                payload = record.payload or {}

                if (
                    payload.get("source")
                    == KNOWLEDGE_FILE.name
                    and str(record.id) not in current_ids
                ):
                    obsolete_ids.append(record.id)

            if offset is None:
                break

        if obsolete_ids:
            client.delete(
                collection_name=collection,
                points_selector=PointIdsList(
                    points=obsolete_ids
                ),
                wait=True,
            )

        total = client.count(
            collection_name=collection,
            exact=True,
        ).count

        print(f"Points upserted: {len(points)}")
        print(f"Obsolete points removed: {len(obsolete_ids)}")
        print(f"Total stored points: {total}")

        print("-" * 60)
        print("KNOWLEDGE INGESTION SUCCESSFUL")

    finally:
        client.close()


if __name__ == "__main__":
    ingest_knowledge()
