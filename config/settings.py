from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # ===============================
    # Groq (Llama models)
    # ===============================
    # Groq hosts open models (Llama, etc.) behind an OpenAI-compatible API,
    # used here in place of Gemini, whose free tier was being exhausted
    # during testing. Get a free key at https://console.groq.com (no
    # credit card required).
    #
    # Model choice matters for free-tier limits, not just quality:
    #   - llama-3.1-8b-instant     : ~14,400 requests/day free -- default,
    #                                since the goal here is not running out
    #                                of quota again. Good enough for RAG QA.
    #   - llama-3.3-70b-versatile  : ~1,000 requests/day free -- noticeably
    #                                better reasoning quality, but 14x fewer
    #                                free requests. Swap in via GROQ_MODEL
    #                                in .env if quality matters more than
    #                                request volume for your use case.
    # Free-tier numbers change over time -- check https://console.groq.com
    # for current limits per model.

    GROQ_API_KEY: str
    GROQ_MODEL: str = "llama-3.1-8b-instant"

    # ===============================
    # Embedding
    # ===============================

    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384

    # ===============================
    # Chunking
    # ===============================
    # 500/100 tended to cram unrelated resume sections (name+contact+education)
    # into one chunk, diluting narrow-fact queries (e.g. "what is the name").
    # 250/50 (tried as a fix) over-corrected: it fragmented multi-paragraph
    # sections like "Projects" into many small pieces, so a query like
    # "what are the projects" couldn't retrieve all of them within TOP_K.
    # 400/80 is a middle ground: small enough to isolate short fact-like
    # sections, large enough that a single project's title+bullets usually
    # stays in one or two overlapping chunks.

    CHUNK_SIZE: int = 400
    CHUNK_OVERLAP: int = 80

    # ===============================
    # Retrieval
    # ===============================
    # For small documents (a handful of KB, e.g. a resume or policy doc),
    # retrieving generously and letting the LLM's grounding instructions
    # do the precision filtering is more robust than aggressively capping
    # retrieval -- the LLM's context window has plenty of headroom for this.
    # MAX_CONTEXT_CHUNKS is now actually enforced in routers/query.py (it
    # was previously defined but never applied), so it must be set high
    # enough not to truncate a legitimate multi-item answer.

    TOP_K: int = 15
    MIN_SIMILARITY_SCORE: float = 0.15
    MAX_CONTEXT_CHUNKS: int = 15

    # ===============================
    # Storage
    # ===============================

    VECTOR_DB_PATH: str = "vector_db"

    # ===============================
    # Handbook (fixed single source document)
    # ===============================
    # There is no upload flow anymore -- the app always answers from this
    # one PDF, indexed automatically on first startup (see app.py). Point
    # HANDBOOK_PATH at the real file before deploying.

    HANDBOOK_PATH: str = "data/handbook.pdf"
    HANDBOOK_TITLE: str = "SWAYAM Handbook"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()