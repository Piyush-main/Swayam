from fastapi import APIRouter

from config.settings import settings
from services.vector_store import documents


router = APIRouter(
    prefix="/metrics",
    tags=["Metrics"]
)


@router.get("")
def get_metrics():

    total_chunks = len(documents)

    # There is exactly one fixed source document (the handbook); report 1
    # once it's indexed, 0 before that.
    unique_documents = 1 if total_chunks > 0 else 0

    average_chunk_length = 0

    if total_chunks:

        average_chunk_length = round(
            sum(
                len(document["text"])
                for document in documents
            ) / total_chunks,
            2
        )

    return {

        "documents_indexed": unique_documents,

        "chunks_indexed": total_chunks,

        "average_chunk_length": average_chunk_length,

        "embedding_model": settings.EMBEDDING_MODEL,

        "embedding_dimension": settings.EMBEDDING_DIMENSION,

        "top_k": settings.TOP_K,

        "similarity_threshold": settings.MIN_SIMILARITY_SCORE,

        "vector_store": "FAISS"
    }