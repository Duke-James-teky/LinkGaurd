"""Quiz, question-bank and analytics schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Difficulty = Literal["beginner", "intermediate", "advanced"]
QuestionType = Literal["single", "multi", "true_false"]


class QuizCategoryOut(BaseModel):
    slug: str
    name: str
    description: str
    question_count: int = 0
    attempted: int = 0
    accuracy: float = 0.0


class StartQuizRequest(BaseModel):
    category: str | None = Field(default=None, max_length=80)
    difficulty: Literal["beginner", "intermediate", "advanced", "mixed"] = "mixed"
    count: int = Field(default=10, ge=3, le=25)
    mode: Literal["standard", "daily", "weekly"] = "standard"


class QuizOptionOut(BaseModel):
    id: str
    text: str


class QuizQuestionOut(BaseModel):
    id: str
    order_index: int
    text: str
    question_type: str
    difficulty: str
    category: str
    hint: str | None = None
    options: list[QuizOptionOut]


class QuizStateOut(BaseModel):
    id: str
    status: str
    category: str
    difficulty: str
    question_count: int
    answered_count: int
    started_at: datetime
    completed_at: datetime | None = None
    questions: list[QuizQuestionOut]


class AnswerRequest(BaseModel):
    question_id: str
    option_ids: list[str] = Field(default_factory=list, max_length=10)
    time_spent_ms: int = Field(default=0, ge=0, le=3_600_000)


class AnswerResultOut(BaseModel):
    question_id: str
    is_correct: bool
    correct_option_ids: list[str]
    explanation: str
    hint: str | None = None


class ResultOptionOut(BaseModel):
    id: str
    text: str
    is_correct: bool

class ResultQuestionOut(BaseModel):
    question_id: str
    text: str
    question_type: str
    options: list[ResultOptionOut]
    selected_option_ids: list[str]
    is_correct: bool | None
    explanation: str


class QuizResultOut(BaseModel):
    id: str
    score: float
    correct_count: int
    question_count: int
    duration_seconds: int
    completed_at: datetime | None = None
    recommendation: str
    questions: list[ResultQuestionOut]


class QuizHistoryItem(BaseModel):
    id: str
    category: str
    difficulty: str
    score: float
    correct_count: int
    question_count: int
    status: str
    completed_at: datetime | None = None
    started_at: datetime


class QuestionOptionIn(BaseModel):
    text: str = Field(min_length=1, max_length=300)
    is_correct: bool = False


class QuestionCreateRequest(BaseModel):
    category: str = Field(min_length=2, max_length=80)
    text: str = Field(min_length=10, max_length=1000)
    options: list[QuestionOptionIn] = Field(min_length=2, max_length=8)
    question_type: QuestionType = "single"
    difficulty: Difficulty = "beginner"
    explanation: str = Field(default="", max_length=2000)
    hint: str | None = Field(default=None, max_length=500)
    tags: list[str] = Field(default_factory=list, max_length=10)
    source: str | None = Field(default=None, max_length=200)
    subcategory: str | None = Field(default=None, max_length=120)
    topic: str | None = Field(default=None, max_length=120)
    status: Literal["DRAFT", "PENDING_REVIEW", "PUBLISHED"] = "DRAFT"

    @field_validator("tags")
    @classmethod
    def _tags(cls, value: list[str]) -> list[str]:
        return [tag.strip().lower()[:40] for tag in value if tag.strip()][:10]


class QuestionUpdateRequest(BaseModel):
    category: str | None = Field(default=None, max_length=80)
    text: str | None = Field(default=None, min_length=10, max_length=1000)
    options: list[QuestionOptionIn] | None = Field(default=None, min_length=2, max_length=8)
    question_type: QuestionType | None = None
    difficulty: Difficulty | None = None
    explanation: str | None = Field(default=None, max_length=2000)
    hint: str | None = Field(default=None, max_length=500)
    tags: list[str] | None = Field(default=None, max_length=10)
    source: str | None = Field(default=None, max_length=200)
    subcategory: str | None = Field(default=None, max_length=120)
    topic: str | None = Field(default=None, max_length=120)
    status: Literal["DRAFT", "PENDING_REVIEW", "PUBLISHED", "ARCHIVED"] | None = None
    review_note: str | None = Field(default=None, max_length=1000)


class QuestionReviewRequest(BaseModel):
    note: str | None = Field(default=None, max_length=1000)


class QuestionOptionOut(BaseModel):
    id: str
    text: str
    is_correct: bool


class QuestionAdminOut(BaseModel):
    id: str
    category: str
    category_name: str
    subcategory: str | None = None
    topic: str | None = None
    text: str
    question_type: str
    difficulty: str
    explanation: str
    hint: str | None = None
    tags: list = Field(default_factory=list)
    source: str | None = None
    status: str
    origin: str
    review_note: str | None = None
    options: list[QuestionOptionOut] = Field(default_factory=list)
    times_served: int = 0
    times_answered: int = 0
    accuracy: float = 0.0
    created_at: datetime
    updated_at: datetime


class GenerateQuestionsRequest(BaseModel):
    category: str = Field(min_length=2, max_length=80)
    subcategory: str | None = Field(default=None, max_length=120)
    topic: str | None = Field(default=None, max_length=120)
    difficulty: Difficulty = "beginner"
    question_type: QuestionType = "single"
    count: int = Field(default=5, ge=1, le=15)
    require_explanation: bool = True
    require_hint: bool = True


class GeneratedQuestionDraft(BaseModel):
    text: str
    question_type: str
    difficulty: str
    explanation: str
    hint: str | None = None
    options: list[QuestionOptionIn]
    tags: list[str] = Field(default_factory=list)


class GenerateQuestionsResponse(BaseModel):
    generated: int
    saved: int
    skipped_duplicates: int
    questions: list[dict] = Field(default_factory=list)
    model: str | None = None
    message: str


class ImportRow(BaseModel):
    category: str
    question: str
    option_a: str | None = None
    option_b: str | None = None
    option_c: str | None = None
    option_d: str | None = None
    correct: str
    explanation: str | None = None
    hint: str | None = None
    difficulty: str | None = None
    type: str | None = None
    tags: str | None = None
    source: str | None = None
    subcategory: str | None = None
    topic: str | None = None


class ImportPreviewResponse(BaseModel):
    detected_columns: list[str] = Field(default_factory=list)
    total_rows: int = 0
    valid_rows: list[dict] = Field(default_factory=list)
    errors: list[dict] = Field(default_factory=list)
    duplicates: list[dict] = Field(default_factory=list)
    template_columns: list[str] = Field(default_factory=list)


class ImportPreparedRow(BaseModel):
    """A validated row produced by /admin/questions/import/preview."""

    category: str
    question: str
    options: list[QuestionOptionIn]
    question_type: str = "single"
    difficulty: str = "beginner"
    explanation: str = ""
    hint: str | None = None
    tags: list[str] = Field(default_factory=list)
    source: str | None = None
    subcategory: str | None = None
    topic: str | None = None
    row: int | None = None


class ImportCommitRequest(BaseModel):
    rows: list[ImportPreparedRow]
    status: Literal["DRAFT", "PENDING_REVIEW", "PUBLISHED"] = "PENDING_REVIEW"


class ImportCommitResponse(BaseModel):
    imported: int
    skipped: int
    errors: list[dict] = Field(default_factory=list)


class QuestionPerformance(BaseModel):
    question_id: str
    text: str
    category: str
    attempts: int
    accuracy: float
    difficulty: str


class CategoryPerformance(BaseModel):
    category: str
    attempts: int
    accuracy: float


class QuestionAnalyticsOut(BaseModel):
    total_questions: int
    published_questions: int
    pending_review: int
    total_attempts: int
    overall_accuracy: float
    average_response_ms: int
    most_attempted: list[QuestionPerformance]
    most_missed: list[QuestionPerformance]
    by_category: list[CategoryPerformance]
