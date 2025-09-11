# REST Embedding API

**Document Embedding & Similarity Search API** - FastAPI service untuk document upload, embedding generation, dan semantic search menggunakan PostgreSQL dengan pgvector extension. Mendukung **multi-user system** dengan metadata tracking lengkap.

## ✨ Features

- 🚀 **FastAPI** dengan automatic OpenAPI/Swagger documentation
- 👥 **Multi-user system** - user management dengan tracking siapa upload apa
- 📄 **Document management** - upload file (text/PDF/Word) atau JSON content
- 🤖 **Automatic embedding generation** - otomatis generate vector saat upload
- 🔍 **Vector similarity search** dengan filtering berdasarkan user/model/provider
- 🏗️ **Multiple embeddings per document** - satu dokumen bisa punya embedding dari berbagai user/model
- 📊 **Rich metadata tracking** - track user_id, model_name, provider_name, timestamps
- 🔌 **Multiple embedding providers** - OpenAI, Ollama, dengan fallback ke Mock
- 🐳 **Docker containerization** - setup dalam 1 command
- ⚡ **Async/await architecture** - high performance dengan connection pooling
- 🩺 **Health checks & monitoring** - basic dan detailed health endpoints
- 🔒 **Environment-based configuration** - flexible setup untuk development/production

## Arsitektur System

### **Konsep Utama:**
- **Perpustakaan Digital Terbuka**: Document storage yang dapat diakses publik
- **Multiple Embeddings per Document**: Satu dokumen bisa punya embedding dari berbagai user dengan model berbeda
- **Metadata-Rich**: Setiap embedding disimpan dengan informasi user_id, model_name, provider_name, timestamp
- **Attach/Detach System**: User bisa mengaktifkan/menonaktifkan embedding mereka secara fleksibel
- **Robust Retrieval**: Search dengan filtering berdasarkan user, model, provider, atau kombinasi

### **Database Schema:**
- **documents**: Menyimpan dokumen asli (tanpa embedding)
- **users**: Data user yang membuat embedding  
- **embeddings**: Menyimpan embedding vectors dengan metadata lengkap
- **Relasi**: Many-to-many antara documents dan users melalui embeddings

## Struktur Project

```
rest_embed/
├── api/                    # FastAPI endpoints dan logic
│   ├── main.py            # Main FastAPI application
│   ├── schema.py          # Pydantic schemas (User, Document, Embedding)
│   └── crud.py            # Database operations (UserCRUD, DocumentCRUD, EmbeddingCRUD)
├── db/                     # Database related files
│   ├── connection.py      # Database connection pool
│   ├── models.py          # Pydantic models
│   └── init.sql           # Database schema (users, documents, embeddings)
├── provider/               # Embedding providers
│   ├── __init__.py        # Provider factory
│   ├── openai_provider.py # OpenAI integration
│   ├── ollama_provider.py # Ollama integration
│   └── mock_provider.py   # Development/testing provider
├── utils/                  # Utility functions
│   ├── health.py          # Health check utilities
│   └── logging.py         # Logging configuration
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

## API Endpoints

API ini menyediakan endpoints lengkap untuk document management, user management, embedding generation, dan similarity search. Semua endpoints sudah dilengkapi dengan OpenAPI/Swagger documentation.

### 🏥 Health Check

#### Basic Health Check
```http
GET /health
```
**Response:**
```json
{
    "status": "healthy",
    "message": "Service is running",
    "timestamp": "2025-09-11T10:00:00"
}
```

#### Detailed Health Check  
```http
GET /health/detailed
```
**Response:** Includes database connectivity and provider status.

### 👥 User Management

#### Create User
```http
POST /users/
Content-Type: multipart/form-data

username: john_doe
email: john@example.com
```

**Response:**
```json
{
    "message": "User created successfully",
    "user": {
        "id": 1,
        "username": "john_doe", 
        "email": "john@example.com",
        "created_at": "2025-09-11T10:00:00"
    }
}
```

#### Get User by ID
```http
GET /users/{user_id}
```

**Response:**
```json
{
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com", 
    "created_at": "2025-09-11T10:00:00"
}
```

### 📄 Document Management

#### Create Document (JSON)
```http
POST /documents/
Content-Type: application/json

{
    "title": "AI Research Paper",
    "content": "This paper discusses machine learning and artificial intelligence...",
    "uploaded_by": 1
}
```

**Response:**
```json
{
    "id": 1,
    "title": "AI Research Paper",
    "content": "This paper discusses machine learning...",
    "file_name": null,
    "file_type": null,
    "file_size": null,
    "uploaded_by": 1,
    "created_at": "2025-09-11T10:00:00",
    "updated_at": "2025-09-11T10:00:00"
}
```

> **Note:** Document akan otomatis generate embedding saat dibuat.

#### Upload File
```http
POST /documents/upload/
Content-Type: multipart/form-data

file: [FILE] (text/plain, application/pdf, .docx)
title: "Optional Document Title"
user_id: 1
```

**Response:**
```json
{
    "message": "File uploaded and processed successfully",
    "document_id": 2,
    "file_info": {
        "filename": "research.txt",
        "content_type": "text/plain",
        "size": 1024,
        "title": "Research Document"
    }
}
```

> **Supported file types:** 
> - `text/plain` (.txt)
> - `application/pdf` (.pdf) 
> - `application/msword` (.doc)
> - `application/vnd.openxmlformats-officedocument.wordprocessingml.document` (.docx)

#### Get Document
```http
GET /documents/{document_id}
```

#### List Documents (Paginated)
```http
GET /documents/?skip=0&limit=100
```

**Response:**
```json
[
    {
        "id": 1,
        "title": "AI Research Paper",
        "content": "This paper discusses...",
        "file_name": "research.pdf",
        "file_type": "application/pdf",
        "file_size": 2048,
        "uploaded_by": 1,
        "created_at": "2025-09-11T10:00:00",
        "updated_at": "2025-09-11T10:00:00"
    }
]
```

#### Delete Document
```http
DELETE /documents/{document_id}
```

**Response:**
```json
{
    "message": "Document deleted successfully"
}
```

### 🤖 Embedding Management

#### Get Document Embeddings
```http
GET /documents/{document_id}/embeddings/
```

**Response:**
```json
{
    "document_id": 1,
    "embeddings": [
        {
            "id": 1,
            "user_id": 1,
            "model_name": "openai",
            "provider_name": "openai", 
            "is_active": true,
            "created_at": "2025-09-11T10:00:00"
        }
    ]
}
```

#### Create Additional Embedding
```http
POST /documents/{document_id}/embeddings/
Content-Type: multipart/form-data

user_id: 1
model_name: "text-embedding-3-small"
provider_name: "openai"
```

**Response:**
```json
{
    "message": "Embedding created successfully",
    "embedding": {
        "id": 2,
        "document_id": 1,
        "user_id": 1,
        "model_name": "text-embedding-3-small",
        "provider_name": "openai",
        "created_at": "2025-09-11T10:00:00"
    }
}
```

### 🔍 Similarity Search

#### Semantic Search
```http
POST /search/similarity/
Content-Type: application/json

{
    "query": "machine learning artificial intelligence",
    "limit": 5,
    "threshold": 0.7,
    "user_id": 1,
    "model_name": "openai",
    "provider_name": "openai"
}
```

**Response:**
```json
{
    "results": [
        {
            "id": 1,
            "title": "AI Research Paper",
            "content": "This paper discusses machine learning...",
            "similarity": 0.95,
            "created_at": "2025-09-11T10:00:00",
            "embedding_info": {
                "user_id": 1,
                "model_name": "openai",
                "provider_name": "openai"
            }
        }
    ],
    "total": 1,
    "search_metadata": {
        "query": "machine learning artificial intelligence",
        "limit": 5,
        "threshold": 0.7,
        "filters_applied": {
            "user_id": 1,
            "model_name": "openai"
        }
    }
}
```

**Search Parameters:**
- `query` (required): Text to search for
- `limit` (optional): Max results (1-50, default: 5)
- `threshold` (optional): Similarity threshold (0.0-1.0, default: 0.7)
- `user_id` (optional): Filter by user ID
- `model_name` (optional): Filter by model name  
- `provider_name` (optional): Filter by provider name

## Complete Workflow Example

### 1. Create User
```bash
curl -X POST "http://localhost:8000/users/" \
  -F "username=researcher" \
  -F "email=researcher@example.com"
```

### 2. Upload Document
```bash
curl -X POST "http://localhost:8000/documents/upload/" \
  -F "file=@research_paper.txt" \
  -F "title=My Research Paper" \
  -F "user_id=1"
```

### 3. Search Similar Documents
```bash
curl -X POST "http://localhost:8000/search/similarity/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "machine learning neural networks",
    "limit": 5,
    "threshold": 0.7
  }'
```

### 4. Check Document Embeddings
```bash
curl "http://localhost:8000/documents/1/embeddings/"
```

## API Documentation

Setelah service berjalan, Anda dapat mengakses:

- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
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

### Complete Workflow Example

```python
import requests
import json

base_url = "http://localhost:8000"

# 1. Create user
user_response = requests.post(f"{base_url}/users/", json={
    "username": "researcher1",
    "email": "researcher@example.com"
})
user = user_response.json()
user_id = user['id']

# 2. Upload document
doc_response = requests.post(f"{base_url}/documents/", json={
    "title": "AI Research Paper",
    "content": "This paper discusses advanced machine learning techniques...",
    "uploaded_by": user_id
})
doc = doc_response.json()
doc_id = doc['id']

# 3. Create embedding with OpenAI
embedding_response = requests.post(f"{base_url}/documents/{doc_id}/embeddings/", json={
    "user_id": user_id,
    "model_name": "text-embedding-ada-002", 
    "provider_name": "openai"
})
embedding = embedding_response.json()

# 4. Search with filtering
search_response = requests.post(f"{base_url}/search/similarity/", json={
    "query": "machine learning research",
    "limit": 5,
    "threshold": 0.7,
    "user_id": user_id,  # Only search embeddings from this user
    "model_name": "text-embedding-ada-002"  # Only OpenAI embeddings
})
results = search_response.json()

print(f"Found {results['total']} similar documents")
for result in results['results']:
    print(f"- {result['title']} (similarity: {result['similarity']:.2f})")
    print(f"  Embedded by user {result['embedding_info']['user_id']} using {result['embedding_info']['model_name']}")

# 5. Detach embedding (user decides to deactivate)
requests.put(f"{base_url}/embeddings/{embedding['id']}/detach")

# 6. Re-attach embedding later
requests.put(f"{base_url}/embeddings/{embedding['id']}/attach")
```

### Multi-User Multi-Model Scenario

```python
# Multiple users can embed the same document with different models
# Document ID 1 might have embeddings from:

# User 1 with OpenAI ada-002
requests.post(f"{base_url}/documents/1/embeddings/", json={
    "user_id": 1,
    "model_name": "text-embedding-ada-002",
    "provider_name": "openai"
})

# User 2 with Ollama 
requests.post(f"{base_url}/documents/1/embeddings/", json={
    "user_id": 2, 
    "model_name": "nomic-embed-text",
    "provider_name": "ollama"
})

# User 1 with different OpenAI model
requests.post(f"{base_url}/documents/1/embeddings/", json={
    "user_id": 1,
    "model_name": "text-embedding-3-large", 
    "provider_name": "openai"
})

# Now search can filter by any combination:
# - All embeddings: no filters
# - Only user 1: user_id=1
# - Only OpenAI models: provider_name="openai"  
# - User 1 + specific model: user_id=1 & model_name="text-embedding-ada-002"
```

### cURL Examples

```bash
# Create user
curl -X POST "http://localhost:8000/users/" \
     -H "Content-Type: application/json" \
     -d '{
       "username": "researcher1",
       "email": "researcher@example.com"
     }'

# Create document  
curl -X POST "http://localhost:8000/documents/" \
     -H "Content-Type: application/json" \
     -d '{
       "title": "AI Research Paper",
       "content": "This paper discusses machine learning techniques...",
       "uploaded_by": 1
     }'

# Create embedding
curl -X POST "http://localhost:8000/documents/1/embeddings/" \
     -H "Content-Type: application/json" \
     -d '{
       "user_id": 1,
       "model_name": "text-embedding-ada-002",
       "provider_name": "openai"
     }'

# Search with filtering
curl -X POST "http://localhost:8000/search/similarity/" \
     -H "Content-Type: application/json" \
     -d '{
       "query": "artificial intelligence",
       "limit": 5,
       "threshold": 0.7,
       "user_id": 1,
       "model_name": "text-embedding-ada-002"
     }'

# Detach embedding
curl -X PUT "http://localhost:8000/embeddings/1/detach"

# Re-attach embedding  
curl -X PUT "http://localhost:8000/embeddings/1/attach"
```

## Use Cases

### 1. **Digital Library dengan Multiple Contributors**
- Multiple researchers dapat meng-embed dokumen yang sama dengan model favorit mereka
- Setiap embedding disimpan dengan metadata siapa yang membuatnya
- Search dapat di-filter berdasarkan contributor tertentu

### 2. **Model Comparison dan A/B Testing**
- Embed dokumen yang sama dengan multiple models (OpenAI vs Ollama)
- Compare search results dari model yang berbeda
- Track performance dan accuracy per model

### 3. **Personal vs Shared Embeddings**
- User dapat membuat embedding personal (hanya mereka yang bisa search)  
- Atau share embedding mereka untuk akses publik
- Attach/detach untuk control visibility

### 4. **Research Collaboration**
- Research team dapat share documents
- Setiap member dapat create embedding dengan preferred model
- Collaborative search dengan filtering by team member atau model

### 5. **Embedding Evolution**
- Track historical embeddings saat model di-update
- Keep multiple versions of embeddings untuk same document
- Rollback ke embedding model sebelumnya jika diperlukan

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

### Database Schema

```sql
-- Users table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Documents table (without embeddings)
CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    file_name VARCHAR(255),
    file_type VARCHAR(50),
    file_size INTEGER,
    uploaded_by INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Embeddings table with metadata
CREATE TABLE embeddings (
    id SERIAL PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    model_name VARCHAR(100) NOT NULL,
    provider_name VARCHAR(50) NOT NULL,
    embedding_vector vector(1536) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(document_id, user_id, model_name, provider_name)
);
```

### Key Database Features

- **Constraint UNIQUE**: Prevents duplicate embeddings (same user + document + model combination)
- **CASCADE DELETE**: Deleting document removes all its embeddings
- **is_active flag**: Enables attach/detach functionality  
- **Rich indexing**: Optimized for similarity search and metadata filtering
- **pgvector indexes**: Both cosine and L2 distance support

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

## 📚 Documentation

Dokumentasi lengkap tersedia dalam folder `docs/`:

- **[Quick Reference](docs/QUICK_REFERENCE.md)** - Cheat sheet untuk commands dan endpoints
- **[API Examples](docs/API_EXAMPLES.md)** - Contoh lengkap curl dan Python untuk semua endpoints
- **[Architecture Guide](docs/ARCHITECTURE.md)** - Penjelasan arsitektur dan design patterns
- **[Development Guide](docs/DEVELOPMENT.md)** - Setup development environment dan best practices

### Online Documentation

Setelah service berjalan, akses dokumentasi interaktif di:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Postman Collection

Import collection Postman dari `docs/postman/REST_Embedding_API.postman_collection.json` untuk testing yang mudah.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details.
