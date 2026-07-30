@echo off
setlocal EnableExtensions
chcp 65001 >nul

cd /d "%~dp0"

set "PROJECT_ROOT=%~dp0"
set "PYTHON_EXE=C:\Users\888888\miniconda3\envs\ai_voice\python.exe"
set "BACKEND_PORT=8000"
set "LOCAL_LLM_PORT=8001"
set "LOCAL_LLM_MODEL_ID=Qwen/Qwen2.5-1.5B-Instruct"
set "BACKEND_URL=http://127.0.0.1:%BACKEND_PORT%"
set "LOCAL_LLM_URL=http://127.0.0.1:%LOCAL_LLM_PORT%"
set "QWEN_MODEL_DIR=%PROJECT_ROOT%models\Qwen--Qwen2.5-1.5B-Instruct\snapshots\master"
set "QWEN_MODEL_DIR_NESTED=%PROJECT_ROOT%models\models\Qwen--Qwen2.5-1.5B-Instruct\snapshots\master"
set "MODEL_READY="

if exist "%QWEN_MODEL_DIR%\model.safetensors" set "MODEL_READY=1"
if exist "%QWEN_MODEL_DIR%\model.safetensors.index.json" set "MODEL_READY=1"
if exist "%QWEN_MODEL_DIR%\pytorch_model.bin" set "MODEL_READY=1"
if exist "%QWEN_MODEL_DIR%\pytorch_model.bin.index.json" set "MODEL_READY=1"
if exist "%QWEN_MODEL_DIR_NESTED%\model.safetensors" set "MODEL_READY=1"
if exist "%QWEN_MODEL_DIR_NESTED%\model.safetensors.index.json" set "MODEL_READY=1"
if exist "%QWEN_MODEL_DIR_NESTED%\pytorch_model.bin" set "MODEL_READY=1"
if exist "%QWEN_MODEL_DIR_NESTED%\pytorch_model.bin.index.json" set "MODEL_READY=1"

echo ============================================
echo   RAG Knowledge Base
echo   Python env: ai_voice (conda)
echo   Open: %BACKEND_URL%/
echo ============================================
echo.

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Python not found: %PYTHON_EXE%
    pause
    exit /b 1
)

if not exist "frontend\package.json" (
    echo [ERROR] frontend\package.json not found. Please run this script from the project root.
    pause
    exit /b 1
)

echo [1/4] Checking frontend dependencies...
if not exist "frontend\node_modules" (
    echo   node_modules missing, installing...
    pushd frontend
    call npm.cmd install
    if errorlevel 1 (
        popd
        echo [ERROR] Frontend dependency install failed.
        pause
        exit /b 1
    )
    popd
) else (
    echo   node_modules found, skipping install.
)
echo.

echo [2/4] Building frontend...
pushd frontend
call npm.cmd run build
if errorlevel 1 (
    popd
    echo [ERROR] Frontend build failed.
    pause
    exit /b 1
)
popd
echo   Frontend build complete.
echo.

echo [3/4] Starting backend and local LLM...
echo   Backend: %BACKEND_URL%/
echo   Docs:    %BACKEND_URL%/docs
echo   Local LLM docs: %LOCAL_LLM_URL%/docs
echo.

if defined MODEL_READY (
    echo   Local Qwen model found, starting local LLM...
    start "Local LLM API" /D "%PROJECT_ROOT%" "%PYTHON_EXE%" -m api.local_llm_api

    echo   Waiting for local LLM to become ready...
    call :wait_for_http "%LOCAL_LLM_URL%/v1/models" 300
    if errorlevel 1 (
        echo [ERROR] Local LLM did not become ready in time.
        echo Check the Local LLM window for the startup error.
        pause
        exit /b 1
    )
) else (
    if exist "%QWEN_MODEL_DIR%\model.safetensors.incomplete" (
        echo   Local Qwen model is incomplete. Chat will fall back until the full model is downloaded.
    ) else if exist "%QWEN_MODEL_DIR_NESTED%\model.safetensors.incomplete" (
        echo   Local Qwen model is incomplete. Chat will fall back until the full model is downloaded.
    ) else (
        echo   Local Qwen model not found. Chat will fall back until the full model is downloaded.
    )
)

start "RAG Backend" /D "%PROJECT_ROOT%" "%PYTHON_EXE%" -m uvicorn api.main:app --host 127.0.0.1 --port %BACKEND_PORT%

echo.
echo Waiting for backend to become ready...
set "BACKEND_READY="
for /L %%I in (1,1,90) do (
    curl.exe -fsS "%BACKEND_URL%/api/health" >nul 2>&1
    if not errorlevel 1 (
        set "BACKEND_READY=1"
        goto :backend_ready
    )
    timeout /t 1 /nobreak >nul
)

:backend_ready
if not defined BACKEND_READY (
    echo [ERROR] Backend did not become ready in time.
    echo Check the backend window for the startup error.
    pause
    exit /b 1
)

echo Backend is ready.
echo [4/4] Opening browser...
start "" "%BACKEND_URL%/"

echo.
echo Services started. Close the backend window to stop the project.
pause
exit /b 0

:wait_for_http
set "WAIT_URL=%~1"
set "WAIT_TIMEOUT=%~2"
for /L %%I in (1,1,%WAIT_TIMEOUT%) do (
    curl.exe -fsS "%WAIT_URL%" >nul 2>&1 && exit /b 0
    timeout /t 1 /nobreak >nul
)
exit /b 1
