#!/bin/bash

# Quick Test Script for AI Data Builder
echo "🧪 AI Data Builder - Quick Test"
echo "================================"
echo ""

# Test 1: Backend Health
echo "1. Testing Backend Health..."
BACKEND_STATUS=$(curl -s http://localhost:8000/health 2>/dev/null)
if [ "$BACKEND_STATUS" == '{"status":"ok"}' ]; then
    echo "   ✅ Backend is running"
else
    echo "   ❌ Backend is not responding"
    exit 1
fi

# Test 2: Frontend
echo "2. Testing Frontend..."
FRONTEND_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:5173 2>/dev/null)
if [ "$FRONTEND_STATUS" == "200" ]; then
    echo "   ✅ Frontend is running"
else
    echo "   ❌ Frontend is not responding"
fi

# Test 3: API Endpoints
echo "3. Testing API Endpoints..."
SCENARIOS=$(curl -s http://localhost:8000/api/v1/data/scenarios 2>/dev/null)
if [ ! -z "$SCENARIOS" ]; then
    echo "   ✅ Scenarios endpoint working"
else
    echo "   ⚠️  Scenarios endpoint not responding"
fi

# Test 4: Database
echo "4. Checking Database..."
if [ -f "backend/sql_app.db" ]; then
    echo "   ✅ Database file exists"
else
    echo "   ⚠️  Database file not found (will be created on first use)"
fi

echo ""
echo "================================"
echo "✅ Quick test complete!"
echo ""
echo "📱 Access Points:"
echo "   Frontend: http://localhost:5173"
echo "   Backend API: http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "📖 See TESTING_GUIDE.md for detailed testing instructions"

