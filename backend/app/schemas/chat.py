from pydantic import BaseModel
from typing import Optional, List, Any, Dict
from datetime import datetime


class ChatRequest(BaseModel):
    question: str


class ChatSource(BaseModel):
    content: str
    document: str
    page: Optional[int] = None


class EvaluationMetric(BaseModel):
    score: Optional[float] = None
    reasoning: Optional[str] = None
    relevant_chunks: Optional[int] = None
    total_chunks: Optional[int] = None
    supported_claims: Optional[int] = None
    total_claims: Optional[int] = None


class RAGEvaluation(BaseModel):
    context_precision: Optional[EvaluationMetric] = None
    context_recall: Optional[EvaluationMetric] = None
    answer_relevance: Optional[EvaluationMetric] = None
    overall_score: Optional[float] = None


class ChatResponse(BaseModel):
    id: int
    project_id: int
    user_id: int
    question: str
    answer: str
    sources: Optional[List[Any]] = []
    evaluation: Optional[Dict[str, Any]] = None
    created_at: datetime

    class Config:
        from_attributes = True
