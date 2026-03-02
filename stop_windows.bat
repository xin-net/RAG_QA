@echo off
echo Stopping RAG Knowledge Base System...

taskkill /F /IM uvicorn.exe /T 2>nul
taskkill /F /IM streamlit.exe /T 2>nul
taskkill /F /IM python.exe /FI "WINDOWTITLE eq RAG_Knowledge_Base_Backend*" /T 2>nul

echo All processes stopped.
pause
