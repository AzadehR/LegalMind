"""
vectorstore.py – ChromaDB retriever wrapper used by all agents.
"""
import os
from functools import lru_cache
from typing import List, Tuple

import chromadb
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from src.config import (
    GOOGLE_API_KEY, CHROMA_DIR, CHROMA_COLLECTION,
    EMBEDDING_MODEL, RETRIEVAL_K
)

os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY


@lru_cache(maxsize=1)
def _get_client():
    return chromadb.PersistentClient(path=str(CHROMA_DIR))


@lru_cache(maxsize=1)
def _get_embeddings():
    return GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)


def get_collection():
    client = _get_client()
    return client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        metadata={"hnsw:space": "cosine"}
    )


def similarity_search(query: str, k: int = RETRIEVAL_K,
                      contract_filter: str = None) -> List[dict]:
    """
    Return top-k chunks most similar to `query`.
    Optional `contract_filter` restricts to a specific contract file name.
    """
    embeddings = _get_embeddings()
    query_vec = embeddings.embed_query(query)

    collection = get_collection()
    where = {"source_file": contract_filter} if contract_filter else None

    results = collection.query(
        query_embeddings=[query_vec],
        n_results=k,
        where=where,
        include=["documents", "metadatas", "distances"]
    )

    chunks = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    ):
        chunks.append({
            "text": doc,
            "metadata": meta,
            "score": round(1 - dist, 4)   # cosine similarity
        })
    return chunks


def list_contracts() -> List[str]:
    """Return unique contract file names in the vector store."""
    collection = get_collection()
    result = collection.get(include=["metadatas"])
    names = list({m.get("contract_name", "unknown") for m in result["metadatas"]})
    return sorted(names)


def collection_size() -> int:
    return get_collection().count()
