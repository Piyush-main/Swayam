import re
import time

from config.settings import settings
from utils.logger import logger
from services.embeddings import generate_embeddings
from services.vector_store import search


_STOPWORDS = {
    "what", "is", "are", "the", "a", "an", "of", "in", "on", "for", "to",
    "and", "or", "was", "were", "has", "have", "did", "do", "does", "this",
    "that", "with", "from", "who", "how", "when", "where", "which", "it",
    "as", "by", "at", "be", "been", "candidate", "candidates",
}


def _keyword_boost(question: str, chunk_text: str) -> float:
    """
    Small hybrid-retrieval nudge, applied on top of embedding similarity.

    Pure semantic search can rank a jargon-heavy but genuinely relevant chunk
    (e.g. a technical project description full of domain terms) below an
    unrelated, plainly-worded chunk, purely because of how the embedding
    model represents dense technical text vs. plain questions. If the
    question's significant (non-stopword) terms appear verbatim in a chunk,
    give it a small, capped boost to correct for that -- without overriding
    genuine semantic mismatches, since the cap keeps this a tie-breaker/
    correction, not a replacement for semantic ranking.
    """
    terms = {
        term for term in re.findall(r"[a-zA-Z]{3,}", question.lower())
        if term not in _STOPWORDS
    }

    if not terms:
        return 0.0

    text_lower = chunk_text.lower()
    matches = sum(1 for term in terms if term in text_lower)

    return min(0.15, 0.05 * matches)


def retrieve(question: str, k: int = settings.TOP_K):

    start_time = time.perf_counter()

    question_embedding = generate_embeddings(
        [question]
    )[0]

    retrieved_documents = search(
        question_embedding,
        k
    )

    for document in retrieved_documents:
        boost = _keyword_boost(question, document["text"])
        if boost:
            document["score"] = min(1.0, document["score"] + boost)

    elapsed = (
        time.perf_counter() - start_time
    ) * 1000

    logger.info(
        "Retrieved %d chunks",
        len(retrieved_documents)
    )

    if retrieved_documents:

        scores = [
            doc["score"]
            for doc in retrieved_documents
        ]

        logger.info(
            "Similarity (post keyword-boost) | Max: %.4f | Avg: %.4f | Min: %.4f",
            max(scores),
            sum(scores) / len(scores),
            min(scores)
        )

    logger.info(
        "Retrieval completed in %.2f ms",
        elapsed
    )

    return retrieved_documents