import faiss
import numpy as np
import pickle
import os

from config.settings import settings

os.makedirs(settings.VECTOR_DB_PATH, exist_ok=True)

# FAISS Index
index = faiss.IndexFlatIP(settings.EMBEDDING_DIMENSION)

# Metadata store -- one entry per indexed chunk
documents = []


def add_embeddings(chunks: list[dict], embeddings) -> None:
    """
    Stores embeddings in FAISS and keeps the matching chunk metadata
    (text + page number) for retrieval and citation.

    `chunks` is a list of {"text": str, "page_number": int} dicts, in the
    same order as `embeddings`.
    """
    global documents

    embeddings = np.array(embeddings, dtype="float32")
    faiss.normalize_L2(embeddings)
    index.add(embeddings)

    start = len(documents)

    for i, chunk in enumerate(chunks):
        documents.append({
            "id": start + i,
            "page_number": chunk["page_number"],
            "text": chunk["text"]
        })

    save_index()


def search(query_embedding, k=3):
    """Searches FAISS and returns matching chunks with similarity scores."""
    query_embedding = np.array([query_embedding], dtype="float32")
    faiss.normalize_L2(query_embedding)

    scores, indices = index.search(query_embedding, k)

    results = []

    for score, idx in zip(scores[0], indices[0]):
        if idx == -1 or idx >= len(documents):
            continue

        document = documents[idx].copy()
        document["score"] = float(score)
        results.append(document)

    return results


def save_index():
    faiss.write_index(index, os.path.join(settings.VECTOR_DB_PATH, "index.faiss"))

    with open(os.path.join(settings.VECTOR_DB_PATH, "documents.pkl"), "wb") as f:
        pickle.dump(documents, f)


def load_index():
    global index
    global documents

    index_path = os.path.join(settings.VECTOR_DB_PATH, "index.faiss")
    docs_path = os.path.join(settings.VECTOR_DB_PATH, "documents.pkl")

    if os.path.exists(index_path):
        index = faiss.read_index(index_path)

    if os.path.exists(docs_path):
        with open(docs_path, "rb") as f:
            documents = pickle.load(f)


def is_indexed() -> bool:
    return len(documents) > 0


def reset_index() -> None:
    """Clears the in-memory index. Used before a fresh ingest run."""
    global index
    global documents

    index = faiss.IndexFlatIP(settings.EMBEDDING_DIMENSION)
    documents = []
