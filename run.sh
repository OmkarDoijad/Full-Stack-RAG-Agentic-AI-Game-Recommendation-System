#!/usr/bin/env bash
set -e

################################################################################
# 📌 HOW TO USE THIS SCRIPT
#
# 1. Make this file executable (ONLY ONCE):
#       chmod +x run.sh
#
# 2. Run the entire system with:
#       ./run.sh
#
# This will:
#   ✔ Start the Postgres (pgvector) Docker database
#   ✔ Activate your Python virtual environment
#   ✔ Start the Steam backend on PORT 8001
#   ✔ Start the Orchestrator backend on PORT 8000
#   ✔ Start the React frontend on PORT 5173
#
# After it runs, open the app in your browser:
#       http://localhost:5173
#
# When you press CTRL + C, this script will automatically stop the backend
# services cleanly (Steam + Orchestrator). The database stays running unless
# you stop it with:
#       docker compose down
#
################################################################################

# Always run from project root
cd "$(dirname "$0")"

echo "📦 Starting Postgres (pgvector) via docker compose..."
docker compose up -d

echo "🐍 Activating virtual environment..."
if [ -d "venv" ]; then
  # shellcheck disable=SC1091
  source venv/bin/activate
else
  echo "❌ venv not found. Create it first: python -m venv venv"
  exit 1
fi

# Start Steam microservice on 8001 in background
echo "🎮 Starting Steam service on http://127.0.0.1:8001 ..."
uvicorn src.backend.steam.steam_api:app --reload --port 8001 &
STEAM_PID=$!

# Start Orchestrator on 8000 in background
echo "🧠 Starting Orchestrator on http://127.0.0.1:8000 ..."
uvicorn src.backend.orchestrator:app --reload --port 8000 &
ORCH_PID=$!

cleanup() {
  echo ""
  echo "🧹 Stopping backend services..."
  if kill -0 "$STEAM_PID" 2>/dev/null; then
    kill "$STEAM_PID" || true
  fi
  if kill -0 "$ORCH_PID" 2>/dev/null; then
    kill "$ORCH_PID" || true
  fi
  echo "✅ Backends stopped. Docker DB is still running (use 'docker compose down' to stop it)."
}
trap cleanup EXIT

# Start frontend last so logs appear clean
echo "🌐 Starting frontend (Vite) on http://localhost:5173 ..."
cd src 
cd frontend
npm run dev
