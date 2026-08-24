@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul

REM Avoid a system-level DEBUG=release overriding .env and breaking Pydantic bool parsing.
set "DEBUG=false"
set "PYTHONIOENCODING=utf-8"

echo ====================================
echo Starting SuperBizAgent
echo ====================================
echo.

where uv >nul 2>&1
if errorlevel 1 (
    echo [INFO] uv not found, fallback to pip
    set USE_UV=0
) else (
    echo [OK] uv detected
    set USE_UV=1
)
echo.

echo [1/6] Preparing virtual environment...
if exist ".venv\Scripts\python.exe" (
    echo [INFO] Existing venv found
    if "%USE_UV%"=="1" (
        uv sync
        if errorlevel 1 (
            echo [WARN] uv sync failed, fallback to pip
            ".venv\Scripts\python.exe" -m pip install -e .
            if errorlevel 1 goto :fail
        )
    ) else (
        ".venv\Scripts\python.exe" -m pip install -e .
        if errorlevel 1 goto :fail
    )
) else (
    echo [INFO] Creating new venv
    if "%USE_UV%"=="1" (
        uv sync
        if not errorlevel 1 goto :venv_ready
        echo [WARN] uv sync failed, fallback to python -m venv
    )
    python -m venv .venv
    if errorlevel 1 goto :fail
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    if errorlevel 1 goto :fail
    ".venv\Scripts\python.exe" -m pip install -e .
    if errorlevel 1 goto :fail
)

:venv_ready
set "PY=.venv\Scripts\python.exe"
echo [OK] Python environment ready
echo.

echo [2/6] Checking Docker...
docker ps >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker Desktop is not running
    pause
    exit /b 1
)
echo [OK] Docker is running
echo.

echo [3/6] Starting Milvus...
docker compose -f vector-database.yml up -d
if errorlevel 1 (
    echo [ERROR] Failed to start Milvus
    pause
    exit /b 1
)
timeout /t 10 /nobreak >nul
echo [OK] Milvus started
echo.

echo [4/6] Starting demo order-service...
start "Demo Order Service" "%PY%" -m uvicorn demo_order_service.main:app --host 127.0.0.1 --port 9100
timeout /t 2 /nobreak >nul
echo [OK] Demo order-service started
echo.

echo [5/6] Starting Order Log MCP server...
start "CLS MCP Server" "%PY%" "mcp_servers\cls_server.py"
timeout /t 2 /nobreak >nul
echo [OK] Order Log MCP server started
echo.

echo [6/6] Starting AIOps FastAPI...
start "SuperBizAgent API" "%PY%" -m uvicorn app.main:app --host 0.0.0.0 --port 9900
echo [INFO] Waiting for API startup...
timeout /t 15 /nobreak >nul

curl.exe -s http://localhost:9900/health >nul 2>&1
if errorlevel 1 (
    echo [WARN] API may still be starting
) else (
    echo [OK] FastAPI is healthy
)

echo [INFO] Uploading aiops docs...
for %%f in (aiops-docs\*.md) do (
    echo   uploading %%~nxf
    curl.exe -s -X POST "http://localhost:9900/api/upload" -F "file=@%%f" >nul 2>&1
)

echo.
echo ====================================
echo Startup finished
echo Web UI: http://localhost:9900
echo API Docs: http://localhost:9900/docs
echo Health: http://localhost:9900/health
echo ====================================
pause
exit /b 0

:fail
echo [ERROR] Startup failed
pause
exit /b 1
