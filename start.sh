#!/bin/bash
# Start both backend and frontend dev servers

echo "Starting Data Agent Flow..."
echo ""

# Start backend
echo "Starting Python backend on http://localhost:8000 ..."
cd "$(dirname "$0")/backend"
python -m uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

# Start frontend
echo "Starting Vite frontend on http://localhost:5173 ..."
cd "$(dirname "$0")"
npx vite --host &
FRONTEND_PID=$!

echo ""
echo "Both servers are running:"
echo "  Backend:  http://localhost:8000"
echo "  Frontend: http://localhost:5173"
echo "  API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop both servers."

# Wait for either to exit
wait $BACKEND_PID $FRONTEND_PID
