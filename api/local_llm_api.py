from __future__ import annotations

import asyncio
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

import torch
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from transformers import AutoModelForCausalLM, AutoTokenizer

from rag_pipeline import config
from rag_pipeline.model_paths import resolve_local_snapshot


LOCAL_LLM_PORT = int(os.getenv("LOCAL_LLM_PORT", "8001"))
MODEL_ID = os.getenv("LOCAL_LLM_MODEL_ID", "Qwen/Qwen2.5-1.5B-Instruct")


class Message(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = "local-model"
    messages: List[Message]
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 512
    max_completion_tokens: Optional[int] = None
    stream: Optional[bool] = False
    top_p: Optional[float] = 1.0
    frequency_penalty: Optional[float] = 0.0
    presence_penalty: Optional[float] = 0.0


class Choice(BaseModel):
    index: int
    message: Message
    finish_reason: str


class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[Choice]
    usage: Usage


model = None
tokenizer = None
generation_lock = asyncio.Lock()


def _snapshot_has_weights(model_dir: Path) -> bool:
    return any(
        (model_dir / candidate).exists()
        for candidate in (
            "model.safetensors",
            "pytorch_model.bin",
            "model.safetensors.index.json",
            "pytorch_model.bin.index.json",
        )
    )


def _resolve_model_path() -> Path:
    local_model_path = resolve_local_snapshot(MODEL_ID)
    if local_model_path is None:
        local_model_path = (
            config.PROJECT_ROOT
            / "models"
            / "Qwen--Qwen2.5-1.5B-Instruct"
            / "snapshots"
            / "master"
        )

    if not local_model_path.is_dir():
        raise RuntimeError(f"Local Qwen snapshot not found: {local_model_path}")
    if not _snapshot_has_weights(local_model_path):
        raise RuntimeError(
            f"Local Qwen snapshot is incomplete: {local_model_path}. "
            "Download or copy the full snapshot first."
        )
    return local_model_path


@asynccontextmanager
async def lifespan(app: FastAPI):
    global model, tokenizer

    print("Loading local Qwen model...")
    local_model_path = _resolve_model_path()

    load_kwargs = {
        "torch_dtype": torch.float16 if torch.cuda.is_available() else torch.float32,
        "trust_remote_code": True,
        "low_cpu_mem_usage": True,
    }
    if torch.cuda.is_available():
        load_kwargs["device_map"] = "auto"

    model = AutoModelForCausalLM.from_pretrained(str(local_model_path), **load_kwargs)
    tokenizer = AutoTokenizer.from_pretrained(str(local_model_path), trust_remote_code=True)

    if tokenizer.pad_token_id is None and tokenizer.eos_token_id is not None:
        tokenizer.pad_token = tokenizer.eos_token

    tokenizer.chat_template = (
        "{% for message in messages %}"
        "{{ '<|im_start|>' + message['role'] + '\\n' + message['content'] + '<|im_end|>\\n' }}"
        "{% endfor %}"
        "{% if add_generation_prompt %}"
        "{{ '<|im_start|>assistant\\n' }}"
        "{% endif %}"
    )
    print(f"Model loaded from: {local_model_path}")

    yield

    model = None
    tokenizer = None


app = FastAPI(title="Local Qwen OpenAI-Compatible API", lifespan=lifespan)


@app.get("/")
def read_root():
    return {"message": "Local LLM API Service", "model_id": MODEL_ID}


@app.get("/v1/models")
def list_models():
    return {
        "object": "list",
        "data": [{"id": "local-model", "object": "model", "owned_by": "local"}],
    }


def _run_chat_completion(request: ChatCompletionRequest) -> ChatCompletionResponse:
    global model, tokenizer

    if model is None or tokenizer is None:
        raise HTTPException(status_code=500, detail="Model is not loaded")

    try:
        messages = [{"role": msg.role, "content": msg.content} for msg in request.messages]
        text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=4096)
        inputs = {key: val.to(model.device) for key, val in inputs.items()}
        requested_tokens = request.max_completion_tokens or request.max_tokens or 512
        max_new_tokens = min(
            requested_tokens,
            int(os.getenv("LOCAL_LLM_MAX_NEW_TOKENS", "256")),
        )

        with torch.no_grad():
            generated_ids = model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                temperature=request.temperature or 0.7,
                top_p=request.top_p or 1.0,
                pad_token_id=tokenizer.eos_token_id,
                do_sample=(request.temperature or 0.0) > 0,
            )

        response_text = tokenizer.decode(
            generated_ids[0][len(inputs["input_ids"][0]) :],
            skip_special_tokens=True,
        ).strip()

        prompt_tokens = len(inputs["input_ids"][0])
        completion_tokens = len(generated_ids[0]) - prompt_tokens
        total_tokens = prompt_tokens + completion_tokens

        return ChatCompletionResponse(
            id=f"chatcmpl-{int(time.time())}",
            created=int(time.time()),
            model=request.model,
            choices=[
                Choice(
                    index=0,
                    message=Message(role="assistant", content=response_text),
                    finish_reason="stop",
                )
            ],
            usage=Usage(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
            ),
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/v1/chat/completions", response_model=ChatCompletionResponse)
async def chat_completions(request: ChatCompletionRequest):
    async with generation_lock:
        return await asyncio.to_thread(_run_chat_completion, request)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=LOCAL_LLM_PORT)
