"""FastAPI 后端 API 服务 for RAG 知识库.

启动：uvicorn api.main:app --reload --port 8000
"""
from __future__ import annotations

import json
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse

from rag_pipeline import config
from rag_pipeline.convert_mineru import convert_url
from rag_pipeline.embed_bge import BGEEmbedder
from rag_pipeline.pipeline import ingest_one
from rag_pipeline.qa import ask as rag_ask
from rag_pipeline.langchain_agent import ask as agent_ask
from rag_pipeline.langchain_agent import ask_stream as agent_ask_stream
from rag_pipeline.sop_builder import build_video_script, generate_sop
from rag_pipeline.video_render import (
    create_render_job,
    get_asset_status,
    get_download_path,
    get_preview_gif_path,
    get_preview_path,
    get_render_job,
    rerender_job,
    save_uploaded_asset,
)
from rag_pipeline import store_milvus

from api import schemas

# ---------------------------------------------------------------------------
# 全局 BGEEmbedder 单例
# 模型加载很慢（约 20 秒），在顶部初始化一次，search/qa/ingest 全部复用。
# 构造 BGEEmbedder() 本身很轻（不加载模型），真正的模型加载在首次 encode 时
# 懒加载并缓存在实例内部，因此 import 不会阻塞。
# 若初始化失败则置 None，search/qa 时按需懒加载。
# ---------------------------------------------------------------------------
_embedder: Optional[BGEEmbedder] = None

try:
    _embedder = BGEEmbedder()
except Exception:
    _embedder = None


def get_embedder() -> BGEEmbedder:
    """返回全局 embedder 单例；若为 None 则按需懒加载创建。"""
    global _embedder
    if _embedder is None:
        _embedder = BGEEmbedder()
    return _embedder


def should_use_agent(req: schemas.QARequest) -> bool:
    if req.use_agent is not None:
        return req.use_agent
    if req.agent_enabled is not None:
        return req.agent_enabled
    return config.RAG_QA_ENGINE == "agent"


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(title="RAG Knowledge Base API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=schemas.HealthResponse)
def health():
    try:
        chunks = store_milvus.count()
    except Exception:
        chunks = 0
    return {
        "status": "ok",
        "collection": config.MILVUS_COLLECTION,
        "chunks": chunks,
        "dim": config.BGE_DIM,
    }


@app.get("/api/stats", response_model=schemas.StatsResponse)
def stats():
    try:
        documents = store_milvus.list_sources()
        total = store_milvus.count()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"stats failed: {e}")
    return {
        "total_chunks": total,
        "documents": documents,
        "collection": config.MILVUS_COLLECTION,
        "dim": config.BGE_DIM,
    }


@app.post("/api/search", response_model=schemas.SearchResponse)
def search(req: schemas.SearchRequest):
    try:
        embedder = get_embedder()
        hits = store_milvus.search(req.query, top_k=req.top_k, embedder=embedder)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"search failed: {e}")
    return {"query": req.query, "total": len(hits), "hits": hits}


@app.post("/api/qa", response_model=schemas.QAResponse)
def qa(req: schemas.QARequest):
    try:
        embedder = get_embedder()
        history = [{"role": msg.role, "content": msg.content} for msg in req.conversation_history]
        if should_use_agent(req):
            result = agent_ask(
                req.query,
                top_k=req.top_k,
                top_n=req.top_n,
                embedder=embedder,
                conversation_history=history,
            )
        else:
            result = rag_ask(req.query, top_k=req.top_k, top_n=req.top_n,
                             embedder=embedder, strategy=req.strategy,
                             conversation_history=history)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"qa failed: {e}")
    return result


def _qa_stream_generator(req: schemas.QARequest):
    from rag_pipeline.qa import ask_stream
    yield json.dumps(
        {
            "type": "trace",
            "stage": "Plan-and-Solve",
            "thought": "已收到问题，正在准备检索和问答组件。",
            "action": "qa_stream.accept[]",
            "observation": "请求已进入后端流式问答流程。",
        },
        ensure_ascii=False,
    ) + "\n"
    try:
        embedder = get_embedder()
        history = [{"role": msg.role, "content": msg.content} for msg in req.conversation_history]
        stream = (
            agent_ask_stream(
                req.query,
                top_k=req.top_k,
                top_n=req.top_n,
                embedder=embedder,
                conversation_history=history,
            )
            if should_use_agent(req)
            else ask_stream(req.query, top_k=req.top_k, top_n=req.top_n,
                            embedder=embedder, strategy=req.strategy,
                            conversation_history=history)
        )
        for chunk in stream:
            yield f"{chunk}\n"
    except Exception as e:
        yield json.dumps({"type": "error", "message": str(e)}, ensure_ascii=False) + "\n"


@app.post("/api/qa-stream")
def qa_stream(req: schemas.QARequest):
    return StreamingResponse(
        _qa_stream_generator(req),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@app.post("/api/agent", response_model=schemas.QAResponse)
def agent(req: schemas.QARequest):
    try:
        embedder = get_embedder()
        history = [{"role": msg.role, "content": msg.content} for msg in req.conversation_history]
        return agent_ask(
            req.query,
            top_k=req.top_k,
            top_n=req.top_n,
            embedder=embedder,
            conversation_history=history,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"agent failed: {e}")


@app.get("/api/documents", response_model=list[schemas.DocumentItem])
def documents():
    try:
        return store_milvus.list_sources()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"list documents failed: {e}")


@app.delete("/api/documents/{source:path}", response_model=schemas.DeleteDocumentResponse)
def delete_document(source: str):
    try:
        deleted = store_milvus.delete_by_source(source)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"delete failed: {e}")
    return {"source": source, "deleted": deleted}


@app.post("/api/ingest", response_model=schemas.IngestResponse)
def ingest(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="file filename is required")
    config.ensure_data_dirs()
    raw_path = config.DATA_RAW / file.filename
    try:
        content = file.file.read()
        raw_path.write_bytes(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"save upload failed: {e}")

    # .md 直接分块入库(skip_mineru=True)；其余走 MinerU 转换
    is_md = raw_path.suffix.lower() == ".md"
    try:
        embedder = get_embedder()
        result = ingest_one(
            str(raw_path),
            skip_mineru=is_md,
            embedder=embedder,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ingest failed: {e}")
    return {
        "source": file.filename,
        "num_chunks": result.get("num_chunks", 0),
        "markdown": result.get("markdown", ""),
    }


@app.post("/api/ingest-url", response_model=schemas.IngestResponse)
def ingest_url(req: schemas.IngestURLRequest):
    try:
        md_path = convert_url(req.url)
        embedder = get_embedder()
        result = ingest_one(str(md_path), skip_mineru=True, embedder=embedder)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ingest-url failed: {e}")
    return {
        "source": req.url,
        "num_chunks": result.get("num_chunks", 0),
        "markdown": result.get("markdown", ""),
    }


@app.post("/api/rebuild", response_model=schemas.RebuildResponse)
def rebuild():
    try:
        store_milvus.ensure_collection(recreate=True)
        embedder = get_embedder()
        md_files = sorted(config.DATA_MARKDOWN.glob("*.md"))
        for md_file in md_files:
            ingest_one(str(md_file), skip_mineru=True, embedder=embedder)
        final_total = store_milvus.count()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"rebuild failed: {e}")
    return {"status": "ok", "total_chunks": final_total}


@app.post("/api/sop/generate", response_model=schemas.SOPResponse)
def generate_sop_api(req: schemas.SOPGenerateRequest):
    try:
        embedder = get_embedder()
        return generate_sop(
            req.task_goal,
            product_model=req.product_model,
            top_k=req.top_k,
            top_n=req.top_n,
            embedder=embedder,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"sop generation failed: {e}")


@app.post("/api/video-script/generate", response_model=schemas.VideoScriptResponse)
def generate_video_script_api(req: schemas.VideoScriptGenerateRequest):
    try:
        embedder = get_embedder()
        sop = generate_sop(
            req.task_goal,
            product_model=req.product_model,
            top_k=req.top_k,
            top_n=req.top_n,
            embedder=embedder,
        )
        return build_video_script(sop)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"video script generation failed: {e}")


@app.post("/api/video-render/jobs", response_model=schemas.VideoRenderJobResponse)
def create_video_render_job(req: schemas.VideoRenderRequest):
    try:
        script = req.script.model_dump() if hasattr(req.script, "model_dump") else req.script.dict()
        return create_render_job(
            script,
            output_format=req.output_format,
            enable_tts=req.enable_tts,
            tts_voice=req.tts_voice,
            tts_rate=req.tts_rate,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"video render job failed: {e}")


@app.get("/api/video-render/jobs/{job_id}", response_model=schemas.VideoRenderJobResponse)
def video_render_job(job_id: str):
    try:
        return get_render_job(job_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="video render job not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"get video render job failed: {e}")


@app.get("/api/video-render/jobs/{job_id}/assets", response_model=schemas.VideoAssetStatusResponse)
def video_render_assets(job_id: str):
    try:
        return get_asset_status(job_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="video render job not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"get video assets failed: {e}")


@app.post("/api/video-render/jobs/{job_id}/assets/upload", response_model=schemas.VideoAssetStatusResponse)
def upload_video_asset(job_id: str, file: UploadFile = File(...), asset_name: str = Form(default="")):
    if not file.filename:
        raise HTTPException(status_code=400, detail="file filename is required")
    try:
        content = file.file.read()
        return save_uploaded_asset(job_id, file.filename, content, asset_name=asset_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="video render job not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"upload video asset failed: {e}")


@app.post("/api/video-render/jobs/{job_id}/render", response_model=schemas.VideoRenderJobResponse)
def rerender_video_job(job_id: str, req: schemas.VideoRenderOptionsRequest):
    try:
        return rerender_job(
            job_id,
            output_format=req.output_format,
            enable_tts=req.enable_tts,
            tts_voice=req.tts_voice,
            tts_rate=req.tts_rate,
        )
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="video render job not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"rerender video job failed: {e}")


@app.get("/api/video-render/jobs/{job_id}/preview", response_class=FileResponse)
def video_render_preview(job_id: str):
    try:
        return FileResponse(get_preview_path(job_id), media_type="text/html; charset=utf-8")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="video render preview not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"get video render preview failed: {e}")


@app.get("/api/video-render/jobs/{job_id}/preview.gif", response_class=FileResponse)
def video_render_preview_gif(job_id: str):
    try:
        return FileResponse(get_preview_gif_path(job_id), media_type="image/gif")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="video render preview gif not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"get video render preview gif failed: {e}")


@app.get("/api/video-render/jobs/{job_id}/download", response_class=FileResponse)
def video_render_download(job_id: str):
    try:
        path = get_download_path(job_id)
        media_type = "video/mp4" if path.suffix.lower() == ".mp4" else "text/html; charset=utf-8"
        return FileResponse(path, media_type=media_type, filename=path.name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="video render artifact not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"download video render artifact failed: {e}")


# ---------------------------------------------------------------------------
# 静态前端托管：Vue Router history 模式的 SPA fallback
# ---------------------------------------------------------------------------
_frontend_dist = config.PROJECT_ROOT / "frontend" / "dist"
if _frontend_dist.is_dir():
    _index_html = _frontend_dist / "index.html"
    _frontend_assets = _frontend_dist / "assets"

    try:
        app.mount("/assets", StaticFiles(directory=str(_frontend_dist / "assets")), name="frontend_assets")
    except Exception:
        pass

    @app.get("/assets/{asset_path:path}", response_class=FileResponse)
    def frontend_asset(asset_path: str):
        target = (_frontend_assets / asset_path).resolve()
        assets_root = _frontend_assets.resolve()
        if not str(target).startswith(str(assets_root)) or not target.is_file():
            raise HTTPException(status_code=404, detail="frontend asset not found")
        return FileResponse(target)

    @app.get("/{full_path:path}", response_class=FileResponse)
    def spa_fallback(full_path: str):
        return FileResponse(_index_html)
