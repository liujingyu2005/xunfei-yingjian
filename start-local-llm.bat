@echo off
setlocal EnableExtensions
chcp 65001 >nul

cd /d "%~dp0"

set "PROJECT_ROOT=%~dp0"
set "PYTHON_EXE=C:\Users\888888\miniconda3\envs\ai_voice\python.exe"
set "LOCAL_LLM_PORT=8001"
set "LOCAL_LLM_MODEL_ID=Qwen/Qwen2.5-1.5B-Instruct"
set "MODEL_DIR=%PROJECT_ROOT%models\Qwen--Qwen2.5-1.5B-Instruct\snapshots\master"
set "MODEL_DIR_NESTED=%PROJECT_ROOT%models\models\Qwen--Qwen2.5-1.5B-Instruct\snapshots\master"

set "MODEL_READY="
if exist "%MODEL_DIR%\model.safetensors" set "MODEL_READY=1"
if exist "%MODEL_DIR%\model.safetensors.index.json" set "MODEL_READY=1"
if exist "%MODEL_DIR%\pytorch_model.bin" set "MODEL_READY=1"
if exist "%MODEL_DIR%\pytorch_model.bin.index.json" set "MODEL_READY=1"
if exist "%MODEL_DIR_NESTED%\model.safetensors" set "MODEL_READY=1"
if exist "%MODEL_DIR_NESTED%\model.safetensors.index.json" set "MODEL_READY=1"
if exist "%MODEL_DIR_NESTED%\pytorch_model.bin" set "MODEL_READY=1"
if exist "%MODEL_DIR_NESTED%\pytorch_model.bin.index.json" set "MODEL_READY=1"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Python not found: %PYTHON_EXE%
    pause
    exit /b 1
)

if not defined MODEL_READY (
    if exist "%MODEL_DIR%\model.safetensors.incomplete" (
        echo [ERROR] The local Qwen model is incomplete.
    ) else if exist "%MODEL_DIR_NESTED%\model.safetensors.incomplete" (
        echo [ERROR] The local Qwen model is incomplete.
    ) else (
        echo [ERROR] The local Qwen model was not found.
    )
    echo Please finish downloading or copying the full snapshot first.
    pause
    exit /b 1
)

echo Starting local LLM API: http://127.0.0.1:%LOCAL_LLM_PORT%/docs
"%PYTHON_EXE%" -m api.local_llm_api

echo.
echo Local LLM stopped.
pause
