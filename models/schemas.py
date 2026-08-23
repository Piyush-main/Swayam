from pydantic import BaseModel, field_validator


class QueryRequest(BaseModel):
    question: str

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Question cannot be empty.")
        return value


class SourceCitation(BaseModel):
    page_number: int
    snippet: str


class RetrievalMetadata(BaseModel):
    chunks_used: int
    highest_similarity: float
    average_similarity: float


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceCitation]
    retrieval: RetrievalMetadata | None = None
    response_time_ms: float
