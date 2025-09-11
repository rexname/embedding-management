# REST Embedding API - Quick Reference

## 🚀 Quick Start Commands

```bash
# 1. Start the service
docker-compose up -d

# 2. Create user
curl -X POST "http://localhost:8000/users/" \
  -F "username=researcher" \
  -F "email=researcher@example.com"

# 3. Upload document  
curl -X POST "http://localhost:8000/documents/upload/" \
  -F "file=@document.txt" \
  -F "user_id=1"

# 4. Search
curl -X POST "http://localhost:8000/search/similarity/" \
  -H "Content-Type: application/json" \
  -d '{"query": "machine learning", "limit": 5}'
```

## 📋 Endpoint Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| **Health** |
| `GET` | `/health` | Basic health check |
| `GET` | `/health/detailed` | Detailed system status |
| **Users** |
| `POST` | `/users/` | Create new user |
| `GET` | `/users/{id}` | Get user by ID |
| **Documents** |
| `POST` | `/documents/` | Create document (JSON) |
| `POST` | `/documents/upload/` | Upload file |
| `GET` | `/documents/` | List documents |
| `GET` | `/documents/{id}` | Get document |
| `DELETE` | `/documents/{id}` | Delete document |
| **Embeddings** |
| `GET` | `/documents/{id}/embeddings/` | Get document embeddings |
| `POST` | `/documents/{id}/embeddings/` | Create new embedding |
| **Search** |
| `POST` | `/search/similarity/` | Semantic similarity search |

## 🔧 Common Request Patterns

### Create User (Form Data)
```bash
curl -X POST "http://localhost:8000/users/" \
  -F "username=USERNAME" \
  -F "email=EMAIL"
```

### Upload Document (File)
```bash
curl -X POST "http://localhost:8000/documents/upload/" \
  -F "file=@FILENAME" \
  -F "title=TITLE" \
  -F "user_id=USER_ID"
```

### Create Document (JSON)
```bash
curl -X POST "http://localhost:8000/documents/" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "TITLE",
    "content": "CONTENT", 
    "uploaded_by": USER_ID
  }'
```

### Search Documents
```bash
curl -X POST "http://localhost:8000/search/similarity/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SEARCH_QUERY",
    "limit": 5,
    "threshold": 0.7,
    "user_id": USER_ID
  }'
```

## 📊 Response Formats

### User Creation Response
```json
{
  "message": "User created successfully",
  "user": {
    "id": 1,
    "username": "researcher", 
    "email": "researcher@example.com",
    "created_at": "2025-09-11T10:00:00"
  }
}
```

### Document Response
```json
{
  "id": 1,
  "title": "Document Title",
  "content": "Document content...",
  "file_name": "document.txt",
  "file_type": "text/plain",
  "file_size": 1024,
  "uploaded_by": 1,
  "created_at": "2025-09-11T10:00:00",
  "updated_at": "2025-09-11T10:00:00"
}
```

### Search Response
```json
{
  "results": [
    {
      "id": 1,
      "title": "Document Title",
      "content": "Document content...",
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
    "query": "search query",
    "limit": 5,
    "threshold": 0.7
  }
}
```

## ⚙️ Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DB_HOST` | PostgreSQL host | `localhost` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `DB_USER` | Database username | `postgres` |
| `DB_PASSWORD` | Database password | `password` |
| `DB_NAME` | Database name | `embeddings_db` |
| `OPENAI_API_KEY` | OpenAI API key | Required for OpenAI |
| `EMBEDDING_PROVIDER` | Provider type | `openai` |
| `LOG_LEVEL` | Logging level | `INFO` |

## 🔍 Search Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `query` | string | ✅ | Text to search for |
| `limit` | integer | ❌ | Max results (1-50, default: 5) |
| `threshold` | float | ❌ | Similarity threshold (0.0-1.0, default: 0.7) |
| `user_id` | integer | ❌ | Filter by user ID |
| `model_name` | string | ❌ | Filter by model name |
| `provider_name` | string | ❌ | Filter by provider |

## 📁 Supported File Types

- **Text**: `text/plain` (.txt)
- **PDF**: `application/pdf` (.pdf)
- **Word**: `application/msword` (.doc)
- **Word XML**: `application/vnd.openxmlformats-officedocument.wordprocessingml.document` (.docx)

## 🐳 Docker Commands

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services  
docker-compose down

# Rebuild
docker-compose up --build -d

# Database only
docker-compose up -d postgres

# API only (after db is running)
docker-compose up -d api
```

## 🔧 Development Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run development server
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# Run with Python
python run.py

# Run tests
python -m pytest tests/

# Test upload flow
python test_upload_flow.py
```

## 📖 Documentation URLs

- **API Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc  
- **Health Check**: http://localhost:8000/health
- **Detailed Health**: http://localhost:8000/health/detailed

## 🛠️ Troubleshooting

### Common Issues

1. **Database Connection Failed**
   ```bash
   # Check if PostgreSQL is running
   docker-compose ps
   
   # Check database logs
   docker-compose logs postgres
   ```

2. **Import Errors**
   ```bash
   # Install missing dependencies
   pip install -r requirements.txt
   ```

3. **Embedding Provider Issues**
   ```bash
   # Check environment variables
   echo $OPENAI_API_KEY
   echo $EMBEDDING_PROVIDER
   ```

4. **File Upload Issues**
   - Check file type is supported
   - Ensure file size is reasonable
   - Verify user_id exists

### Health Check Debugging
```bash
# Basic check
curl http://localhost:8000/health

# Detailed check (includes DB connectivity)
curl http://localhost:8000/health/detailed
```

## 📈 Performance Tips

1. **Use pagination** for large document lists
2. **Set appropriate thresholds** (0.6-0.8) for search
3. **Use filters** to narrow search scope
4. **Batch uploads** when possible
5. **Monitor health endpoints** for system status

## 🔐 Security Notes

- Currently no authentication required
- All endpoints are publicly accessible
- Consider adding API keys for production
- Database credentials in environment variables
- CORS enabled for all origins (development setup)
