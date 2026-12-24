@echo off
title APL ERP Backend API (FastAPI :8000)
cd /d "%~dp0"
"%~dp0..\venv\Scripts\python.exe" -m uvicorn main:app --host 0.0.0.0 --port 8000
pause
