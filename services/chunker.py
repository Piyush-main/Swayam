from langchain_text_splitters import RecursiveCharacterTextSplitter

from config.settings import settings


_splitter = RecursiveCharacterTextSplitter(
    chunk_size=settings.CHUNK_SIZE,
    chunk_overlap=settings.CHUNK_OVERLAP,
    separators=["\n\n", "\n", ". ", "? ", "! ", " ", ""]
)


def chunk_pages(pages: list[dict]) -> list[dict]:
    """
    Splits each page's text into smaller chunks independently, so every
    chunk stays tied to a single, unambiguous page number. Chunking pages
    separately (rather than the whole document as one string) means a
    chunk never straddles a page boundary, which keeps citations exact.

    Returns a list of {"text": str, "page_number": int} dicts.
    """
    chunks = []

    for page in pages:
        page_chunks = _splitter.split_text(page["text"])

        for chunk in page_chunks:
            chunk = chunk.strip()

            if chunk:
                chunks.append({
                    "text": chunk,
                    "page_number": page["page_number"]
                })

    return chunks
