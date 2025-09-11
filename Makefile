.PHONY: help install dev-install test lint format clean build run docker-up docker-down

# Default target
help:
	@echo "Available commands:"
	@echo "  install      - Install production dependencies"
	@echo "  dev-install  - Install development dependencies"
	@echo "  test         - Run tests"
	@echo "  lint         - Run linting"
	@echo "  format       - Format code"
	@echo "  clean        - Clean cache and temp files"
	@echo "  build        - Build Docker image"
	@echo "  run          - Run application locally"
	@echo "  docker-up    - Start services with Docker Compose"
	@echo "  docker-down  - Stop Docker Compose services"

# Installation
install:
	pip install -r requirements.txt

dev-install:
	pip install -r requirements.txt
	pip install pytest pytest-asyncio httpx black flake8 mypy

# Testing
test:
	pytest tests/ -v

test-integration:
	pytest tests/ -v -m integration

# Code quality
lint:
	flake8 api/ db/ provider/ --max-line-length=100
	mypy api/ db/ provider/ --ignore-missing-imports

format:
	black api/ db/ provider/ tests/ --line-length=100

# Cleanup
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name ".coverage" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +

# Docker
build:
	docker build -t rest-embed-api .

run:
	uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

docker-up:
	docker-compose up --build -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

# Database
db-init:
	docker-compose exec postgres psql -U postgres -d embeddings_db -f /docker-entrypoint-initdb.d/init.sql

db-shell:
	docker-compose exec postgres psql -U postgres -d embeddings_db

# Development helpers
dev-setup: dev-install
	cp .env.example .env
	@echo "Please edit .env file with your configuration"

quick-start:
	python3 run.py

test-api:
	python3 test_example.py

ollama-setup:
	docker-compose --profile ollama up -d ollama
	sleep 10
	docker-compose exec ollama ollama pull nomic-embed-text
