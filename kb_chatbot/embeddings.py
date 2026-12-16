# import requests
# from pgvector.django import CosineDistance

# from .models import Chunks

# OLLAMA_URL = "http://localhost:11434"
# MODEL = "nomic-embed-text"
# BATCH_SIZE = 32


# def _embed(texts):
#     response = requests.post(
#         f"{OLLAMA_URL}/api/embed",
#         json={"model": MODEL, "input": texts},
#         timeout=120,
#     ) 
#     response.raise_for_status()
#     return response.json()["embeddings"]


# def embed_documents(texts):
#     # nomic-embed-text works best with these prefixes
#     prefixed = ["search_document: " + t for t in texts]
#     vectors = []
#     for i in range(0, len(prefixed), BATCH_SIZE): # batch size is just the var simple 32 
#         vectors.extend(_embed(prefixed[i:i + BATCH_SIZE])) # When i = 0: prefixed[0 : 0 + 32] → prefixed[0:32] (items 0 to 31)
#                                                            # When i = 32: prefixed[32 : 32 + 32] → prefixed[32:64] (items 32 to 63)
#                                                            # When i = 64: prefixed[64 : 64 + 32] → prefixed[64:96] (items 64 to the end
#     return vectors


# def embed_query(question):
#     return _embed(["search_query: " + question])[0]


# def search_chunks(company, question, limit=5):
#     vector = embed_query(question)
#     return (
#         Chunks.objects.filter(company_id=company, embedding__isnull=False)
#         .annotate(distance=CosineDistance("embedding", vector))
#         .order_by("distance")[:limit]
#     )















import ollama
from pgvector.django import CosineDistance

from .models import Chunks

MODEL = "nomic-embed-text"
BATCH_SIZE = 32

# Automatically connects to http://localhost:11434 locally,
# and automatically uses OLLAMA_HOST in production/Docker.
client = ollama.Client(timeout=120)


def _embed(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    response = client.embed(model=MODEL, input=texts)
    return response["embeddings"]


def embed_documents(texts: list[str]) -> list[list[float]]:
    clean_texts = [t.strip() for t in texts if t and t.strip()]
    prefixed = [f"search_document: {t}" for t in clean_texts]
    vectors = []
    for i in range(0, len(prefixed), BATCH_SIZE):
        vectors.extend(_embed(prefixed[i : i + BATCH_SIZE]))
    return vectors


def embed_query(question: str) -> list[float]:
    return _embed([f"search_query: {question.strip()}"])[0]


def search_chunks(company, question: str, limit: int = 5):
    vector = embed_query(question)
    return (
        Chunks.objects
        .filter(company_id=company, embedding__isnull=False)
        .annotate(distance=CosineDistance("embedding", vector))
        .order_by("distance")[:limit]
    )