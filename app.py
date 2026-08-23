from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from config.settings import settings
from routers.metrics import router as metrics_router
from routers.query import router as query_router

from services.vector_store import load_index, documents
from services.ingest import ingest_handbook

from utils.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_index()
    try:
        ingest_handbook()
    except FileNotFoundError as e:
        # App still starts (so /health is reachable for debugging), but
        # queries will fail until the handbook PDF is in place.
        logger.error(str(e))
    yield


app = FastAPI(
    title="SWAYAM Handbook Assistant",
    version="2.0.0",
    description=(
        "A RAG chatbot that answers questions about the SWAYAM Handbook, "
        "with page-level source citations. The handbook is fixed and "
        "pre-indexed -- there is no document upload."
    ),
    contact={"name": "Piyush Singh"},
    license_info={"name": "MIT"},
    lifespan=lifespan,
)


app.include_router(query_router)
app.include_router(metrics_router)


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "handbook_indexed": len(documents) > 0,
        "chunks_indexed": len(documents),
        "handbook_title": settings.HANDBOOK_TITLE,
        "version": app.version,
    }


# Serve the chat UI. Static assets (css/js) live under /static; the root
# path serves the chat page itself.
app.mount("/static", StaticFiles(directory="frontend"), name="static")


@app.get("/")
def root():
    return FileResponse("frontend/index.html")
