"""
Pytest configuration for the SWAYAM Handbook Assistant test suite.

Design note: `services/embeddings.py` loads a real SentenceTransformer model
and `services/llm.py` creates a real Groq client, both at *import time*.
Rather than restructuring the app to make those lazy/injectable, this file
swaps in lightweight fakes at the `sys.modules` level before anything is
imported. Zero application code changes; tests run fully offline with no
API key and no model download.

A tiny real 2-page PDF is generated once per session and pointed to via
HANDBOOK_PATH, so the real pypdf/chunking/FAISS pipeline is exercised
end-to-end -- only the embedding vectors and the LLM call are faked.
"""
import hashlib
import os
import struct
import sys
import tempfile
import types

import pytest

# --- 1. Point the app at an isolated, disposable storage dir + test PDF --
_TMP_DIR = tempfile.mkdtemp(prefix="handbook_test_")
os.environ.setdefault("GROQ_API_KEY", "test-key-not-used")
os.environ["VECTOR_DB_PATH"] = os.path.join(_TMP_DIR, "vector_db")
os.environ["HANDBOOK_PATH"] = os.path.join(_TMP_DIR, "handbook.pdf")
# Fake embeddings below carry no real semantic meaning, so don't let the
# similarity threshold reject legitimate test retrievals.
os.environ["MIN_SIMILARITY_SCORE"] = "0.0"

EMBEDDING_DIM = 384


def _build_test_pdf(path: str) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(path, pagesize=A4)
    pages = [
        "Annual leave is 24 days per year for all employees.",
        "Sick leave requires a medical certificate after 2 consecutive days.",
    ]
    for text in pages:
        c.setFont("Helvetica", 12)
        c.drawString(72, 700, text)
        c.showPage()
    c.save()


_build_test_pdf(os.environ["HANDBOOK_PATH"])


def _fake_embed(text: str):
    """Deterministic pseudo-embedding: same text -> same vector, every time."""
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    raw = (digest * ((EMBEDDING_DIM * 4) // len(digest) + 1))[: EMBEDDING_DIM * 4]
    floats = struct.unpack(f"{EMBEDDING_DIM}f", raw)
    # Keep values small/finite so FAISS inner-product math stays well-behaved
    return [f % 1.0 for f in floats]


# --- 2. Fake `sentence_transformers` so no model is downloaded -----------
_fake_st_module = types.ModuleType("sentence_transformers")


class _FakeSentenceTransformer:
    def __init__(self, *args, **kwargs):
        pass

    def encode(self, texts, convert_to_numpy=True, normalize_embeddings=True):
        return [_fake_embed(t) for t in texts]


_fake_st_module.SentenceTransformer = _FakeSentenceTransformer
sys.modules["sentence_transformers"] = _fake_st_module


# --- 3. Fake `groq` so no real Groq API call is made ----------------------
_fake_groq_module = types.ModuleType("groq")


class _FakeMessage:
    def __init__(self, content):
        self.content = content


class _FakeChoice:
    def __init__(self, content):
        self.message = _FakeMessage(content)


class _FakeChatCompletion:
    def __init__(self, content):
        self.choices = [_FakeChoice(content)]


class _FakeCompletions:
    def create(self, model, messages):
        return _FakeChatCompletion(
            "Annual leave is 24 days per year. (Page 1)"
        )


class _FakeChat:
    def __init__(self):
        self.completions = _FakeCompletions()


class _FakeGroqClient:
    def __init__(self, api_key=None):
        self.chat = _FakeChat()


_fake_groq_module.Groq = _FakeGroqClient
sys.modules["groq"] = _fake_groq_module


@pytest.fixture()
def client():
    """A TestClient with the test handbook indexed fresh for each test."""
    from fastapi.testclient import TestClient

    from app import app
    from services import vector_store

    with TestClient(app) as test_client:
        # The app's startup event ingests the test handbook automatically
        # (see app.py -> ingest_handbook()). Nothing further needed here.
        yield test_client

    vector_store.reset_index()
