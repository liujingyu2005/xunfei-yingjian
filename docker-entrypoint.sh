#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="${PROJECT_ROOT:-/app}"
BACKEND_PORT="${BACKEND_PORT:-8000}"
LOCAL_LLM_PORT="${LOCAL_LLM_PORT:-8001}"
LOCAL_LLM_MODEL_ID="${LOCAL_LLM_MODEL_ID:-Qwen/Qwen2.5-1.5B-Instruct}"
LOCAL_LLM_STARTUP_TIMEOUT="${LOCAL_LLM_STARTUP_TIMEOUT:-600}"

MODEL_DIRS=(
  "${PROJECT_ROOT}/models/${LOCAL_LLM_MODEL_ID//\//--}/snapshots/master"
  "${PROJECT_ROOT}/models/models/${LOCAL_LLM_MODEL_ID//\//--}/snapshots/master"
)

MODEL_DIR=""
for candidate in "${MODEL_DIRS[@]}"; do
  if [[ -f "${candidate}/model.safetensors" || \
        -f "${candidate}/model.safetensors.index.json" || \
        -f "${candidate}/pytorch_model.bin" || \
        -f "${candidate}/pytorch_model.bin.index.json" ]]; then
    MODEL_DIR="${candidate}"
    break
  fi
done

if [[ -z "${MODEL_DIR}" ]]; then
  echo "[ERROR] Local Qwen model not found."
  echo "[ERROR] Checked:"
  for candidate in "${MODEL_DIRS[@]}"; do
    echo "  - ${candidate}"
  done
  echo "[ERROR] Mount the models directory into /app/models before starting the container."
  exit 1
fi

wait_for_http() {
  local url="$1"
  local timeout="$2"
  local elapsed=0
  while (( elapsed < timeout )); do
    if curl -fsS "$url" >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
    elapsed=$((elapsed + 2))
  done
  return 1
}

cleanup() {
  if [[ -n "${BACKEND_PID:-}" ]] && kill -0 "${BACKEND_PID}" >/dev/null 2>&1; then
    kill "${BACKEND_PID}" >/dev/null 2>&1 || true
  fi
  if [[ -n "${LLM_PID:-}" ]] && kill -0 "${LLM_PID}" >/dev/null 2>&1; then
    kill "${LLM_PID}" >/dev/null 2>&1 || true
  fi
}

trap cleanup EXIT INT TERM

echo "[INFO] Starting local Qwen API..."
python -m api.local_llm_api &
LLM_PID=$!

if ! wait_for_http "http://127.0.0.1:${LOCAL_LLM_PORT}/v1/models" "${LOCAL_LLM_STARTUP_TIMEOUT}"; then
  echo "[ERROR] Local Qwen API did not become ready in time."
  exit 1
fi

echo "[INFO] Starting FastAPI backend..."
python -m uvicorn api.main:app --host 0.0.0.0 --port "${BACKEND_PORT}" &
BACKEND_PID=$!

if ! wait_for_http "http://127.0.0.1:${BACKEND_PORT}/api/health" 120; then
  echo "[ERROR] Backend did not become ready in time."
  exit 1
fi

echo "[INFO] Services are ready."

while true; do
  if ! kill -0 "${LLM_PID}" >/dev/null 2>&1; then
    echo "[ERROR] Local Qwen API exited unexpectedly."
    wait "${LLM_PID}" || true
    exit 1
  fi

  if ! kill -0 "${BACKEND_PID}" >/dev/null 2>&1; then
    wait "${BACKEND_PID}" || true
    exit 1
  fi

  wait -n "${LLM_PID}" "${BACKEND_PID}" || true
done
