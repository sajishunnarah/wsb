#!/bin/bash

# Frontend-only development script
# Assumes backend is running separately (either via Docker or locally)

echo "⚛️  Starting WSB Tracker Frontend (Development)"

cd frontend

# Install dependencies if needed
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
fi

# Set environment variables
export BACKEND_URL=${BACKEND_URL:-"http://localhost:8000"}
export NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL:-"/api"}

echo "🔗 Backend URL: $BACKEND_URL"
echo "🌐 Frontend will be available at: http://localhost:3000"
echo ""
echo "💡 Make sure the backend is running!"
echo "   - For Docker: docker-compose -f docker-compose.dev.yml up backend"
echo "   - For local: cd backend && source venv/bin/activate && uvicorn app.main:app --reload"
echo ""

npm run dev