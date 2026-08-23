from sentence_transformers import SentenceTransformer
from config.settings import settings


model = SentenceTransformer(
    settings.EMBEDDING_MODEL
)


def generate_embeddings(chunks: list[str]):
    return model.encode(
        chunks,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

