# SWAYAM Handbook Assistant

A RAG chatbot that answers questions about the SWAYAM Handbook (a fixed,
pre-indexed PDF) with page-level source citations. There is no document
upload -- the handbook is baked into the deployment and indexed
automatically on first startup.

## How it works

1. `data/handbook.pdf` is parsed **page by page** (`services/parser.py`).
2. Each page's text is chunked independently (`services/chunker.py`), so
   every chunk stays tied to exactly one page number -- never ambiguous.
3. Chunks are embedded (`sentence-transformers/all-MiniLM-L6-v2`) and
   stored in a FAISS index (`services/vector_store.py`), persisted to
   `vector_db/`.
4. A question retrieves the most relevant chunks, and the LLM (Groq/Llama)
   is instructed to cite `(Page N)` after every claim it makes
   (`services/llm.py`, `routers/query.py`).
5. The API returns both the answer text and a structured `sources` list
   (one entry per cited page, with a text snippet), which the frontend
   renders as clickable "stamp" badges.

## Local development

```bash
cp .env.example .env               # then add your real GROQ_API_KEY
pip install -r requirements.txt
# put the real handbook PDF at data/handbook.pdf (or set HANDBOOK_PATH)
uvicorn app:app --reload
```

Open http://localhost:8000 for the chat UI. `/docs` has the interactive
API reference.

```bash
pytest                             # runs fully offline (fakes the
                                    # embedding model and Groq client --
                                    # see tests/conftest.py)
```

## Deploying to Render.com

### ⚠️ Memory note before you deploy

The embedding model (`sentence-transformers` + PyTorch) plus FAISS need
more headroom than Render's **free** web service tier offers (512 MB RAM,
0.1 CPU). For a book-length PDF like the full Handbook, use at least the
**Starter** plan (512 MB / 0.5 CPU, $7/mo) -- and if you see the service
crash or the deploy log show it being OOM-killed during startup ingest,
step up to **Standard** (2 GB / 1 CPU, $25/mo). `requirements.txt` already
pins CPU-only PyTorch wheels to keep the install as small as possible.

### Steps

1. **Push this project to a GitHub repo** (the `.gitignore` already keeps
   `.env` and `vector_db/` out of git).
2. **Replace `data/handbook.pdf`** with the real, full Swayam Handbook PDF
   before pushing.
3. In Render: **New → Blueprint**, point it at your repo. Render will read
   `render.yaml` and set up the web service automatically.
   - If you'd rather click through manually instead of using the
     Blueprint: **New → Web Service** → your repo → Environment:
     **Docker** → plan: **Starter** or higher.
4. Set the **`GROQ_API_KEY`** environment variable in the Render dashboard
   (Settings → Environment). Never commit it to git.
5. Deploy. Watch the logs -- on first boot you should see:
   ```
   Ingesting handbook from data/handbook.pdf ...
   Extracted text from N pages.
   Split into M chunks.
   Handbook ingested successfully in Xs.
   ```
6. Once live, visit the service URL -- the chat UI is served at `/`.
   `/health` reports indexing status; `/metrics` reports index stats.

### Why a persistent disk?

`render.yaml` attaches a small persistent disk at `vector_db/`. Without
it, Render's ephemeral filesystem means every restart re-runs ingestion
(slow, and wastes CPU on the smallest plans). With it, ingestion only
happens once, then reloads instantly on restart.

## Project layout

```
app.py                 FastAPI app: lifespan (auto-ingest), routes, static UI
config/settings.py      All tunables (chunk size, TOP_K, handbook path, ...)
services/
  parser.py              PDF -> per-page text
  chunker.py              per-page text -> page-tagged chunks
  embeddings.py            chunks -> vectors
  vector_store.py           FAISS index + chunk metadata (incl. page_number)
  ingest.py                  orchestrates the above at startup
  retriever.py              embeds a question, searches FAISS, keyword-boosts
  llm.py                     prompts Groq/Llama, requires (Page N) citations
routers/
  query.py                POST /query -> answer + page citations
  metrics.py                GET /metrics -> index stats
models/schemas.py       Pydantic request/response models
frontend/                Chat UI (vanilla HTML/CSS/JS), served at /
tests/                  pytest suite, fully offline (see conftest.py)
data/handbook.pdf       The fixed source document (replace before deploying)
```
