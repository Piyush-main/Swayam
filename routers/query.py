import time

from fastapi import APIRouter, HTTPException

from models.schemas import (
    QueryRequest,
    QueryResponse,
    RetrievalMetadata,
    SourceCitation
)

from services.retriever import retrieve
from services.llm import generate_answer

from utils.logger import logger
from config.settings import settings


router = APIRouter(
    prefix="/query",
    tags=["Query"]
)


def _empty_response(start: float) -> QueryResponse:
    return QueryResponse(
        answer="I couldn't find the answer in the handbook.",
        sources=[],
        retrieval=None,
        response_time_ms=round((time.perf_counter() - start) * 1000, 2)
    )


@router.post("", response_model=QueryResponse)
async def query_document(data: QueryRequest):

    start = time.perf_counter()
    logger.info("Received query: %s", data.question)

    try:
        retrieved_documents = retrieve(data.question)

        if not retrieved_documents:
            logger.warning("No relevant chunks found.")
            return _empty_response(start)

        retrieved_documents.sort(key=lambda x: x["score"], reverse=True)

        # Remove duplicate chunks
        unique_documents = []
        seen_chunks = set()

        for document in retrieved_documents:
            chunk = document["text"].strip()
            if chunk in seen_chunks:
                continue
            seen_chunks.add(chunk)
            unique_documents.append(document)

        retrieved_documents = unique_documents

        # Similarity threshold filtering
        retrieved_documents = [
            document for document in retrieved_documents
            if document["score"] >= settings.MIN_SIMILARITY_SCORE
        ]

        if not retrieved_documents:
            logger.warning("No chunks met the similarity threshold.")
            return _empty_response(start)

        # Cap how many chunks are actually sent to the LLM (already sorted
        # by similarity descending, so this keeps the strongest matches).
        retrieved_documents = retrieved_documents[:settings.MAX_CONTEXT_CHUNKS]

        # Build context with an explicit page marker per chunk, so the LLM
        # can (and is instructed to) cite the page a fact came from.
        context = "\n\n".join(
            f"[Page {document['page_number']}]\n{document['text']}"
            for document in retrieved_documents
        )

        logger.info("Context length: %d characters", len(context))

        answer = generate_answer(question=data.question, context=context)

        # Page-level citations: one entry per unique page, keeping the
        # highest-scoring chunk's text as the snippet, sorted by page order.
        best_per_page = {}
        for document in retrieved_documents:
            page = document["page_number"]
            if page not in best_per_page or document["score"] > best_per_page[page]["score"]:
                best_per_page[page] = document

        sources = [
            SourceCitation(
                page_number=page,
                snippet=(doc["text"][:220] + "...") if len(doc["text"]) > 220 else doc["text"]
            )
            for page, doc in sorted(best_per_page.items())
        ]

        retrieval = RetrievalMetadata(
            chunks_used=len(retrieved_documents),
            highest_similarity=round(max(doc["score"] for doc in retrieved_documents), 4),
            average_similarity=round(
                sum(doc["score"] for doc in retrieved_documents) / len(retrieved_documents), 4
            )
        )

        response_time = round((time.perf_counter() - start) * 1000, 2)
        logger.info("Generated response successfully in %.2f ms", response_time)

        return QueryResponse(
            answer=answer,
            sources=sources,
            retrieval=retrieval,
            response_time_ms=response_time
        )

    except Exception:
        logger.exception("Error while processing query.")
        raise HTTPException(status_code=500, detail="Internal Server Error")
