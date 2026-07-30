@echo off
setlocal EnableExtensions
chcp 65001 >nul

cd /d "%~dp0"

where docker >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker is not installed or not in PATH.
    pause
    exit /b 1
)

echo Starting Docker Compose stack...
echo This will build the image, start local Qwen, start the FastAPI backend, and keep logs visible.
docker compose up --build

echo.
echo Docker Compose stopped.
pause
