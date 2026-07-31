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


class SourceReference(BaseModel):
    source: Optional[str] = None
    heading_path: Optional[str] = None
    score: float = 0.0
    text: Optional[str] = None


class SOPGenerateRequest(BaseModel):
    task_goal: str = Field(..., min_length=1, description="需要生成 SOP 的操作目标")
    product_model: str = Field(default="", description="产品型号或产品名称")
    top_k: int = Field(default=20, ge=1, le=200)
    top_n: int = Field(default=5, ge=1, le=20)


class SOPStep(BaseModel):
    step_no: int
    action: str
    target: str = ""
    expected_result: str = ""
    screen_requirement: str = ""
    voice_text: str = ""
    subtitle: str = ""
    source: Optional[str] = None


class SOPCommonError(BaseModel):
    symptom: str
    solution: str


class SOPResponse(BaseModel):
    task_title: str
    product_model: str = ""
    preconditions: list[str] = Field(default_factory=list)
    steps: list[SOPStep] = Field(default_factory=list)
    expected_result: str = ""
    common_errors: list[SOPCommonError] = Field(default_factory=list)
    safety_notes: list[str] = Field(default_factory=list)
    sources: list[SourceReference] = Field(default_factory=list)
    confidence: str = "low"


class VideoScriptGenerateRequest(SOPGenerateRequest):
    pass


class VideoScene(BaseModel):
    type: str
    duration: int = 5
    text: Optional[str] = None
    asset: Optional[str] = None
    voice: Optional[str] = None
    subtitle: Optional[str] = None
    transition: str = "cut"
    overlay: Optional[str] = None
    highlight_area: Optional[str] = None


class VideoScriptResponse(BaseModel):
    title: str
    product_model: str = ""
    scenes: list[VideoScene] = Field(default_factory=list)
    sop: SOPResponse
    render_status: str = "script_ready"
    notes: list[str] = Field(default_factory=list)


class VideoRenderRequest(BaseModel):
    script: VideoScriptResponse
    output_format: str = Field(default="auto", description="auto/mp4/preview")
    enable_tts: bool = Field(default=False, description="是否生成 TTS 配音")
    tts_voice: str = Field(default="zh-CN-XiaoxiaoNeural", description="Edge TTS 音色")
    tts_rate: str = Field(default="+0%", description="Edge TTS 语速")


class VideoRenderOptionsRequest(BaseModel):
    output_format: str = Field(default="auto", description="auto/mp4/preview")
    enable_tts: bool = Field(default=False, description="是否生成 TTS 配音")
    tts_voice: str = Field(default="zh-CN-XiaoxiaoNeural", description="Edge TTS 音色")
    tts_rate: str = Field(default="+0%", description="Edge TTS 语速")


class VideoRenderJobResponse(BaseModel):
    job_id: str
    status: str
    title: str
    message: str
    script_path: str
    preview_path: str
    preview_gif_path: str = ""
    output_path: str = ""
    preview_url: str
    download_url: str = ""
    asset_dir: str = ""
    ffmpeg_available: bool = False
    used_real_assets: int = 0
    total_expected_assets: int = 0
    ready_assets: int = 0
    missing_assets: list[str] = Field(default_factory=list)
    tts_available: bool = False
    tts_enabled: bool = False
    tts_ready: bool = False
    tts_voice: str = ""
    tts_rate: str = "+0%"
    tts_dir: str = ""
    tts_tracks_ready: int = 0
    tts_tracks_total: int = 0
    tts_engine: str = ""
    tts_fallback_used: bool = False
    subtitle_path: str = ""
    subtitle_ready: bool = False


class VideoAssetItem(BaseModel):
    asset_name: str
    expected: bool = True
    uploaded: bool = False
    relative_path: str = ""
    absolute_path: str = ""
    size_bytes: int = 0


class VideoAssetStatusResponse(BaseModel):
    job_id: str
    asset_dir: str
    ffmpeg_available: bool = False
    render_ready: bool = False
    total_expected_assets: int = 0
    ready_assets: int = 0
    missing_assets: list[str] = Field(default_factory=list)
    assets: list[VideoAssetItem] = Field(default_factory=list)
    tts_available: bool = False
    tts_enabled: bool = False
    tts_ready: bool = False
    tts_voice: str = ""
    tts_rate: str = "+0%"
    tts_dir: str = ""
    tts_tracks_ready: int = 0
    tts_tracks_total: int = 0
    tts_engine: str = ""
    tts_fallback_used: bool = False
    subtitle_path: str = ""
    subtitle_ready: bool = False
