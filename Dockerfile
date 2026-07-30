FROM node:20-bookworm-slim AS frontend-builder

WORKDIR /app
COPY frontend/package*.json ./frontend/
RUN cd frontend && npm ci && npm run build

FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    BACKEND_PORT=8000 \
    LOCAL_LLM_PORT=8001 \
    LOCAL_LLM_MODEL_ID=Qwen/Qwen2.5-1.5B-Instruct \
    LLM_API_KEY=local \
    LLM_BASE_URL=http://127.0.0.1:8001/v1 \
    LLM_MODEL=local-model \
    RAG_QA_ENGINE=agent \
    AGENT_MAX_TOKENS=512 \
    RAG_MILVUS_URI=data/milvus.db

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash curl libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY api /app/api
COPY rag_pipeline /app/rag_pipeline
COPY frontend /app/frontend
COPY docs /app/docs
COPY README.md /app/README.md
COPY start.bat /app/start.bat
COPY start-local-llm.bat /app/start-local-llm.bat
COPY docker-entrypoint.sh /app/docker-entrypoint.sh
COPY --from=frontend-builder /app/frontend/dist /app/frontend/dist

RUN mkdir -p /app/data/raw /app/data/markdown /app/data/chunks /app/models \
    && chmod +x /app/docker-entrypoint.sh

EXPOSE 8000 8001

HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=5 \
  CMD curl -fsS http://127.0.0.1:8000/api/health >/dev/null || exit 1

CMD ["bash", "/app/docker-entrypoint.sh"]
