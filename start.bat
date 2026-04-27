@echo off
echo Starting Data Agent Flow...
echo.

echo Starting Python backend on http://localhost:8000 ...
start "Backend" cmd /c "cd /d %~dp0backend && python -m uvicorn main:app --reload --port 8000"

echo Starting Vite frontend on http://localhost:5173 ...
start "Frontend" cmd /c "cd /d %~dp0 && npx vite --host"

echo.
echo Both servers are running:
echo   Backend:  http://localhost:8000
echo   Frontend: http://localhost:5173
echo   API Docs: http://localhost:8000/docs
echo.
echo Close the terminal windows to stop the servers.
