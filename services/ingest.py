import os
import time

from config.settings import settings
from utils.logger import logger

from services.parser import read_pdf_pages
from services.chunker import chunk_pages
from services.embeddings import generate_embeddings
from services.vector_store import add_embeddings, is_indexed, reset_index


def ingest_handbook(force: bool = False) -> None:
    """
    Indexes the fixed handbook PDF (settings.HANDBOOK_PATH) into the vector
    store. Skipped automatically if a persisted index already exists,
    unless force=True.
    """
    if is_indexed() and not force:
        logger.info("Handbook already indexed -- skipping ingest.")
        return

    if not os.path.exists(settings.HANDBOOK_PATH):
        raise FileNotFoundError(
            f"Handbook PDF not found at '{settings.HANDBOOK_PATH}'. "
            f"Place the PDF there or update HANDBOOK_PATH."
        )

    logger.info("Ingesting handbook from %s ...", settings.HANDBOOK_PATH)
    start = time.perf_counter()

    if force:
        reset_index()

    pages = read_pdf_pages(settings.HANDBOOK_PATH)
    logger.info("Extracted text from %d pages.", len(pages))

    chunks = chunk_pages(pages)
    logger.info("Split into %d chunks.", len(chunks))

    embeddings = generate_embeddings([chunk["text"] for chunk in chunks])
    logger.info("Generated %d embeddings.", len(embeddings))

    add_embeddings(chunks, embeddings)

    elapsed = time.perf_counter() - start
    logger.info("Handbook ingested successfully in %.1fs.", elapsed)
