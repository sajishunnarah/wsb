#!/bin/bash

# WSB Tracker Development Script
# Run backend and frontend locally for development

set -e

echo "🚀 Starting WSB Tracker Development Environment"

# Check if we're in the right directory
if [ ! -f "docker-compose.yml" ]; then
    echo "❌ Error: Please run this script from the project root directory"
    exit 1
fi

# Function to cleanup background processes
cleanup() {
    echo "🛑 Stopping development servers..."
    kill $(jobs -p) 2>/dev/null || true
    exit 0
}

trap cleanup SIGINT SIGTERM

# Start database with Docker (since it's easier than local PostgreSQL setup)
echo "🐘 Starting PostgreSQL database..."
docker-compose -f docker-compose.dev.yml up -d db

# Wait for database to be ready
echo "⏳ Waiting for database to be ready..."
sleep 5

# Check if database is ready
if ! docker-compose -f docker-compose.dev.yml exec -T db pg_isready -U postgres > /dev/null 2>&1; then
    echo "❌ Database failed to start. Check Docker and try again."
    exit 1
fi

echo "✅ Database is ready!"

# Set environment variables
export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/wsb_tracker"
export CORS_ORIGINS='["http://localhost:3000"]'
export DEBUG="true"

# Start backend in background
echo "🔧 Starting backend server..."
cd backend
if [ ! -d "venv" ]; then
    echo "📦 Creating Python virtual environment..."
    python -m venv venv
fi
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
cd ..

# Start frontend in background
echo "⚛️  Starting frontend server..."
cd frontend
npm install
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "🎉 Development servers started!"
echo "📱 Frontend: http://localhost:3000"
echo "🔌 Backend API: http://localhost:8000"
echo "📚 API Docs: http://localhost:8000/docs"
echo ""
echo "💡 Press Ctrl+C to stop all servers"

# Wait for background processes
wait