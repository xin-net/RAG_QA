@echo off
echo Starting RAG Knowledge Base System...

REM Activate Conda Environment (if needed, assume user is already in it or needs manual activation)
REM call conda activate rag_qa 

echo Starting Backend Server (Port 8000)...
start /b uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

echo Waiting for Backend to initialize...
timeout /t 5 /nobreak >nul

echo Starting Frontend Interface (Port 8501)...
streamlit run frontend/app.py --server.port 8501 --server.address 0.0.0.0

pause
