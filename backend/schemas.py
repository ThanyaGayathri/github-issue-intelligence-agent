
from typing import Any

from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000,
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError("Question cannot be empty.")

        return value


class KnowledgeSource(BaseModel):

    title: str
    score: float
    source: str


class ChatResponse(BaseModel):

    question: str
    answer: str

    knowledge_sources: list[KnowledgeSource]

    sql_call_count: int
    successful_sql_calls: int

    metrics: dict[str, Any]

    retrieval_time_seconds: float
    elapsed_seconds: float


class IssueResponse(BaseModel):

    total: int
    page: int
    page_size: int
    total_pages: int

    issues: list[dict[str, Any]]


class QualityCheck(BaseModel):

    check_name: str
    passed: bool
    violation_count: int


class QualityResponse(BaseModel):

    status: str
    total_checks: int
    passed_checks: int
    failed_checks: int

    checks: list[QualityCheck]


class PipelineResponse(BaseModel):

    status: str
    started_at: str | None = None
    completed_at: str | None = None
    elapsed_seconds: float | None = None
    message: str | None = None
