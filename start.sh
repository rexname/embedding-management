#!/bin/bash

# Startup script for REST Embedding API

set -e

echo "🚀 Starting REST Embedding API..."

# Load environment variables
if [ -f .env ]; then
    echo "📝 Loading environment variables from .env"
    export $(grep -v '^#' .env | xargs)
else
    echo "⚠️  No .env file found, using default values"
fi

# Check if database is ready
echo "🔍 Checking database connection..."
until PGPASSWORD=$DB_PASSWORD psql -h "$DB_HOST" -U "$DB_USER" -d "$DB_NAME" -c '\q'; do
  echo "⏳ PostgreSQL is unavailable - sleeping"
  sleep 1
done

echo "✅ PostgreSQL is up - executing command"

# Start the application
echo "🌟 Starting FastAPI application..."
exec uvicorn api.main:app --host "${API_HOST:-0.0.0.0}" --port "${API_PORT:-8000}" --reload
