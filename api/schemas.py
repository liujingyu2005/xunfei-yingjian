"""Pydantic 请求/响应模型 for RAG API."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class Hit(BaseModel):
    score: float
    text: Optional[str] = None
    source: Optional[str] = None
    heading_path: Optional[str] = None
    chunk_id: Optional[str] = None


class SearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=50, ge=1, le=200)


class SearchResponse(BaseModel):
    query: str
    total: int
    hits: list[Hit]


class ChatMessage(BaseModel):
    role: str
    content: str


class ReasoningTraceStep(BaseModel):
    stage: str
    thought: str
    action: str
    observation: str


class QARequest(BaseModel):
    query: str
    top_k: int = Field(default=20, ge=1, le=200)
    top_n: int = Field(default=3, ge=1, le=20)
    strategy: str = Field(default="none", description="查询变换策略: none/hyde/rewrite/multi_query")
    conversation_history: list[ChatMessage] = Field(default_factory=list, description="对话历史，用于上下文感知的查询重写")
    use_agent: Optional[bool] = Field(default=None, description="Use the LangChain RAG Agent for this request")
    agent_enabled: Optional[bool] = Field(default=None, description="Backward-compatible alias for use_agent")


class QAResponse(BaseModel):
    question: str
    answer: str
    hits: list[Hit]
    reranked: bool = False
    strategy: str = "none"
    transformed_query: str = ""
    queries_used: list[str] = Field(default_factory=list)
    reasoning_trace: list[ReasoningTraceStep] = Field(default_factory=list)
    engine: str = "rag"


class IngestURLRequest(BaseModel):
    url: str


class IngestResponse(BaseModel):
    source: str
    num_chunks: int
    markdown: str


class DocumentItem(BaseModel):
    source: str
    chunks: int


class DeleteDocumentResponse(BaseModel):
    source: str
    deleted: int


class HealthResponse(BaseModel):
    status: str
    collection: str
    chunks: int
    dim: int


class StatsResponse(BaseModel):
    total_chunks: int
    documents: list[DocumentItem]
    collection: str
    dim: int


class RebuildResponse(BaseModel):
    status: str
    total_chunks: int
