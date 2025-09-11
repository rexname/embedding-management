# REST Embedding API

API service untuk document embedding dan similarity search menggunakan PostgreSQL dengan pgvector extension. Support untuk OpenAI dan Ollama sebagai embedding provider.

## Features

- 🚀 FastAPI dengan automatic API documentation
- 🔍 Vector similarity search menggunakan pgvector
- 🤖 Support multiple embedding providers (OpenAI, Ollama)
- 🐳 Docker containerization
- 📝 Complete CRUD operations untuk documents
- 🔄 Async/await support
- 📊 Health checks dan monitoring
- 🔒 Environment-based configuration

## Struktur Project

```
rest_embed/
├── api/                    # FastAPI endpoints dan logic
│   ├── main.py            # Main FastAPI application
│   ├── schema.py          # Pydantic schemas
│   └── crud.py            # Database operations
├── db/                     # Database related files
│   ├── connection.py      # Database connection pool
│   ├── models.py          # Pydantic models
│   └── init.sql           # Database initialization script
├── provider/               # Embedding providers
│   ├── __init__.py        # Provider factory
│   ├── openai_provider.py # OpenAI integration
│   └── ollama_provider.py # Ollama integration
├── docker-compose.yml     # Docker services definition
├── Dockerfile             # API service container
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables
└── README.md             # This file
```

## Quick Start

### Option 1: Automatic Setup (Recommended)

```bash
# Clone dan masuk ke directory
cd rest_embed

# Jalankan quick start script
python3 run.py
```

Script ini akan:
- ✅ Check prerequisites (Python, Docker)
- 📝 Setup environment variables
- 🐳 Start database dan API services
- 🧪 Test API health
- 📋 Show useful URLs

### Option 2: Manual Setup

#### 1. Setup Environment

```bash
cp .env.example .env
# Edit .env file dengan API keys dan configuration Anda
```

### 3. Jalankan dengan Docker Compose

```bash
# Jalankan dengan OpenAI provider
docker-compose up --build

# Atau jalankan dengan Ollama provider
EMBEDDING_PROVIDER=ollama docker-compose --profile ollama up --build
```

### 4. Manual Installation (Tanpa Docker)

```bash
# Install dependencies
pip install -r requirements.txt

# Setup PostgreSQL dengan pgvector
# Jalankan init.sql script

# Set environment variables
export OPENAI_API_KEY="your-api-key"
export DB_HOST="localhost"
# ... other env vars

# Run application
uvicorn api.main:app --reload
```

## API Documentation

Setelah service berjalan, Anda dapat mengakses:

- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Endpoints

### Health Check
```http
GET /health
```

### Documents

#### Create Document
```http
POST /documents/
Content-Type: application/json

{
    "title": "Sample Document",
    "content": "This is the document content that will be embedded."
}
```

#### Get Document
```http
GET /documents/{document_id}
```

#### List Documents
```http
GET /documents/?skip=0&limit=100
```

#### Delete Document
```http
DELETE /documents/{document_id}
```

### Similarity Search

#### Search Similar Documents
```http
POST /search/similarity/
Content-Type: application/json

{
    "query": "artificial intelligence machine learning",
    "limit": 5,
    "threshold": 0.7
}
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_HOST` | Database host | `localhost` |
| `DB_PORT` | Database port | `5432` |
| `DB_USER` | Database user | `postgres` |
| `DB_PASSWORD` | Database password | `password` |
| `DB_NAME` | Database name | `embeddings_db` |
| `OPENAI_API_KEY` | OpenAI API key | Required if using OpenAI |
| `EMBEDDING_PROVIDER` | Provider: `openai` or `ollama` | `openai` |
| `OLLAMA_BASE_URL` | Ollama API URL | `http://localhost:11434` |
| `OLLAMA_MODEL` | Ollama model name | `nomic-embed-text` |

## Usage Examples

### Python Client Example

```python
import requests
import json

# Base URL
base_url = "http://localhost:8000"

# Create document
response = requests.post(f"{base_url}/documents/", json={
    "title": "AI Research Paper",
    "content": "This paper discusses advanced machine learning techniques..."
})
doc = response.json()
print(f"Created document ID: {doc['id']}")

# Search similar documents
response = requests.post(f"{base_url}/search/similarity/", json={
    "query": "machine learning research",
    "limit": 5,
    "threshold": 0.7
})
results = response.json()
print(f"Found {results['total']} similar documents")
```

### cURL Examples

```bash
# Create document
curl -X POST "http://localhost:8000/documents/" \
     -H "Content-Type: application/json" \
     -d '{
       "title": "Sample Document",
       "content": "This is a sample document about AI and ML."
     }'

# Search similar documents
curl -X POST "http://localhost:8000/search/similarity/" \
     -H "Content-Type: application/json" \
     -d '{
       "query": "artificial intelligence",
       "limit": 5,
       "threshold": 0.7
     }'
```

## Development

### Setup Development Environment

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install black flake8 pytest pytest-asyncio

# Run tests
pytest

# Format code
black .

# Lint code
flake8 .
```

### Database Migrations

```bash
# Connect to database
psql -h localhost -U postgres -d embeddings_db

# Check pgvector installation
SELECT * FROM pg_extension WHERE extname = 'vector';

# View documents table
\d documents

# Check indexes
\di
```

## Troubleshooting

### Common Issues

1. **Database Connection Error**
   ```bash
   # Check if PostgreSQL is running
   docker-compose ps
   
   # Check logs
   docker-compose logs postgres
   ```

2. **OpenAI API Key Error**
   ```bash
   # Verify API key is set
   echo $OPENAI_API_KEY
   
   # Test API key
   curl -H "Authorization: Bearer $OPENAI_API_KEY" \
        https://api.openai.com/v1/models
   ```

3. **Ollama Connection Error**
   ```bash
   # Check if Ollama is running
   curl http://localhost:11434/api/tags
   
   # Pull embedding model
   ollama pull nomic-embed-text
   ```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details.
