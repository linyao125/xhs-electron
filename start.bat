@echo off
start "backend" cmd /k "cd /d D:\xhs-electron && python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"
timeout /t 5 /nobreak > nul
start "frontend" cmd /k "cd /d D:\xhs-electron\frontend && npm run dev"
timeout /t 8 /nobreak > nul
start http://localhost:5173
exit
