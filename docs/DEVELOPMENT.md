# Development Guide

## Development Environment Setup

### Prerequisites
- Python 3.8+
- Docker & Docker Compose
- PostgreSQL (if running locally)
- Git

### Quick Setup
```bash
# Clone repository
git clone <repository-url>
cd rest_embed

# Setup using automated script
python3 run.py

# Or manual setup
docker-compose up -d postgres
pip install -r requirements.txt
uvicorn api.main:app --reload
```

## Project Structure

```
rest_embed/
├── api/                    # FastAPI application
│   ├── main.py            # Main app dengan routes
│   ├── schema.py          # Pydantic schemas
│   ├── crud.py            # Database operations
│   └── __pycache__/
├── db/                     # Database related
│   ├── connection.py      # Connection pool
│   ├── models.py          # Pydantic models
│   ├── init.sql           # Database schema
│   └── __pycache__/
├── provider/               # Embedding providers
│   ├── __init__.py        # Provider factory
│   ├── openai_provider.py # OpenAI integration
│   ├── ollama_provider.py # Ollama integration
│   └── mock_provider.py   # Mock untuk testing
├── utils/                  # Utilities
│   ├── health.py          # Health checks
│   ├── logging.py         # Logging setup
│   └── __init__.py
├── tests/                  # Test files
│   ├── test_api.py        # API tests
│   └── conftest.py        # Test configuration
├── docs/                   # Documentation
├── config.py              # Configuration management
├── requirements.txt       # Python dependencies
├── docker-compose.yml     # Docker services
├── Dockerfile             # App container
├── run.py                 # Development runner
└── README.md              # Main documentation
```

## Development Workflow

### 1. Setting up Development Environment

#### Option A: Docker (Recommended)
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f api

# Exec into container
docker-compose exec api bash
```

#### Option B: Local Development
```bash
# Start database only
docker-compose up -d postgres

# Install dependencies
pip install -r requirements.txt

# Run development server
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Environment Variables

Create `.env` file:
```bash
# Database
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=password
DB_NAME=embeddings_db

# Embedding Provider
EMBEDDING_PROVIDER=openai
OPENAI_API_KEY=your_openai_api_key

# Optional: Ollama
OLLAMA_BASE_URL=http://localhost:11434

# Logging
LOG_LEVEL=DEBUG
```

### 3. Database Management

#### Schema Changes
```bash
# Apply new schema
docker-compose exec postgres psql -U postgres -d embeddings_db -f /docker-entrypoint-initdb.d/init.sql

# Reset database
docker-compose down
docker-compose up -d postgres
```

#### Database Inspection
```bash
# Connect to database
docker-compose exec postgres psql -U postgres -d embeddings_db

# Common queries
\dt                          # List tables
\d documents                 # Describe table
SELECT COUNT(*) FROM documents;
SELECT COUNT(*) FROM embeddings;
```

## Code Standards

### Python Code Style
- **Formatter**: Black with 100-character line length
- **Import Sorting**: isort
- **Type Hints**: Required untuk all functions
- **Docstrings**: Google style docstrings

```python
# Example function
async def create_document(document: DocumentCreate) -> DocumentResponse:
    """Create a new document in the database.
    
    Args:
        document: Document data untuk creation
        
    Returns:
        DocumentResponse: Created document dengan metadata
        
    Raises:
        HTTPException: Jika creation fails
    """
    pass
```

### Code Formatting
```bash
# Format code
black api/ db/ provider/ --line-length 100

# Sort imports  
isort api/ db/ provider/

# Type checking
mypy api/ db/ provider/
```

### Linting Configuration
File `pyproject.toml`:
```toml
[tool.black]
line-length = 100
target-version = ['py38']

[tool.isort]
profile = "black"
line_length = 100

[tool.mypy]
python_version = "3.8"
warn_return_any = true
warn_unused_configs = true
```

## Testing

### Test Structure
```
tests/
├── conftest.py           # Pytest configuration
├── test_api.py           # API endpoint tests
├── test_crud.py          # Database operation tests
├── test_providers.py     # Embedding provider tests
└── integration/          # Integration tests
    ├── test_upload_flow.py
    └── test_search_flow.py
```

### Running Tests
```bash
# All tests
pytest tests/

# Specific test file
pytest tests/test_api.py

# With coverage
pytest tests/ --cov=api --cov=db --cov=provider

# Integration tests only
pytest tests/integration/ -m integration

# Exclude integration tests
pytest tests/ -m "not integration"
```

### Test Configuration
```python
# conftest.py
import pytest
import asyncio
from httpx import AsyncClient
from api.main import app

@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

@pytest.fixture
def sample_document():
    return {
        "title": "Test Document",
        "content": "This is test content for embedding",
        "uploaded_by": 1
    }
```

### Example Test
```python
# test_api.py
@pytest.mark.asyncio
async def test_create_document(client, sample_document):
    response = await client.post("/documents/", json=sample_document)
    assert response.status_code == 200
    
    data = response.json()
    assert data["title"] == sample_document["title"]
    assert "id" in data
    assert "created_at" in data
```

## API Development

### Adding New Endpoints

#### 1. Define Schema (`api/schema.py`)
```python
class NewFeatureRequest(BaseModel):
    name: str = Field(..., description="Feature name")
    description: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "Feature Name",
                "description": "Feature description"
            }
        }
```

#### 2. Add CRUD Operations (`api/crud.py`)
```python
class NewFeatureCRUD:
    @staticmethod
    async def create_feature(feature: NewFeatureCreate) -> NewFeatureResponse:
        try:
            async with db.pool.acquire() as conn:
                row = await conn.fetchrow(
                    "INSERT INTO features (name, description) VALUES ($1, $2) RETURNING *",
                    feature.name, feature.description
                )
                return NewFeatureResponse(**row)
        except Exception as e:
            logger.error(f"Failed to create feature: {e}")
            raise
```

#### 3. Create Endpoint (`api/main.py`)
```python
@app.post("/features/",
          response_model=NewFeatureResponse,
          summary="Create new feature",
          description="Create a new feature in the system",
          tags=["Features"])
async def create_feature(feature: NewFeatureRequest):
    try:
        result = await NewFeatureCRUD.create_feature(feature)
        logger.info(f"Created feature with ID: {result.id}")
        return result
    except Exception as e:
        logger.error(f"Failed to create feature: {e}")
        raise HTTPException(status_code=500, detail=str(e))
```

#### 4. Update Documentation
- Add examples ke `docs/API_EXAMPLES.md`
- Update `docs/QUICK_REFERENCE.md`
- Update README API section

#### 5. Add Tests
```python
@pytest.mark.asyncio
async def test_create_feature(client):
    feature_data = {
        "name": "Test Feature",
        "description": "Test description"
    }
    
    response = await client.post("/features/", json=feature_data)
    assert response.status_code == 200
    
    data = response.json()
    assert data["name"] == feature_data["name"]
```

## Database Development

### Schema Migrations
```sql
-- migration_001_add_feature_table.sql
CREATE TABLE IF NOT EXISTS features (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Add index
CREATE INDEX IF NOT EXISTS features_name_idx ON features(name);
```

### Best Practices
1. **Always use transactions** untuk multiple operations
2. **Parameterized queries** untuk SQL injection prevention
3. **Proper indexing** untuk performance
4. **Foreign key constraints** untuk data integrity
5. **Connection pool management** dengan proper acquisition/release

## Provider Development

### Adding New Embedding Provider

#### 1. Create Provider Class
```python
# provider/new_provider.py
from typing import List
import aiohttp
from .base import EmbeddingProvider

class NewEmbeddingProvider(EmbeddingProvider):
    def __init__(self, api_key: str, model: str = "default-model"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.newprovider.com"
    
    async def get_embedding(self, text: str) -> List[float]:
        async with aiohttp.ClientSession() as session:
            headers = {"Authorization": f"Bearer {self.api_key}"}
            payload = {"text": text, "model": self.model}
            
            async with session.post(
                f"{self.base_url}/embeddings",
                json=payload,
                headers=headers
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    return data["embedding"]
                else:
                    raise Exception(f"Provider error: {response.status}")
```

#### 2. Update Factory (`provider/__init__.py`)
```python
def get_embedding_provider() -> EmbeddingProvider:
    provider_type = settings.embedding_provider.lower()
    
    try:
        if provider_type == "openai":
            return OpenAIProvider(settings.openai_api_key)
        elif provider_type == "ollama":
            return OllamaProvider(settings.ollama_base_url)
        elif provider_type == "newprovider":  # Add new provider
            return NewEmbeddingProvider(settings.newprovider_api_key)
        else:
            logger.warning(f"Unknown provider: {provider_type}")
            return MockEmbeddingProvider()
    except Exception as e:
        logger.error(f"Failed to initialize {provider_type}: {e}")
        return MockEmbeddingProvider()
```

#### 3. Add Configuration
```python
# config.py
class Settings(BaseSettings):
    # ... existing settings ...
    newprovider_api_key: Optional[str] = None
    
    class Config:
        env_file = ".env"
```

#### 4. Add Tests
```python
# tests/test_providers.py
@pytest.mark.asyncio
async def test_new_provider():
    provider = NewEmbeddingProvider("test-api-key")
    
    # Mock the HTTP response
    with aioresponses() as m:
        m.post(
            "https://api.newprovider.com/embeddings",
            payload={"embedding": [0.1, 0.2, 0.3]}
        )
        
        embedding = await provider.get_embedding("test text")
        assert embedding == [0.1, 0.2, 0.3]
```

## Debugging

### Logging
```python
# utils/logging.py
import logging
import sys

def setup_logging(level: str = "INFO"):
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("app.log")
        ]
    )

# Usage dalam kode
logger = logging.getLogger(__name__)
logger.info("Operation completed")
logger.error("Operation failed", exc_info=True)
```

### Debug Mode
```bash
# Enable debug logging
export LOG_LEVEL=DEBUG

# Run dengan debug
uvicorn api.main:app --reload --log-level debug
```

### Database Debugging
```python
# Enable SQL query logging
import logging
logging.getLogger("asyncpg").setLevel(logging.DEBUG)
```

### Performance Profiling
```bash
# Install profiling tools
pip install py-spy memory-profiler

# Profile running application
py-spy record -o profile.svg -d 30 -p $(pgrep -f "uvicorn")

# Memory profiling
mprof run uvicorn api.main:app
mprof plot
```

## Deployment

### Production Checklist
- [ ] Environment variables configured
- [ ] Database migrations applied
- [ ] SSL certificates installed
- [ ] CORS configuration restricted
- [ ] Rate limiting enabled
- [ ] Monitoring setup
- [ ] Backup strategy implemented
- [ ] Load testing completed

### Docker Production Build
```dockerfile
# Multi-stage build
FROM python:3.9-slim as builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.9-slim
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.9/site-packages /usr/local/lib/python3.9/site-packages
COPY . .
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Health Monitoring
```bash
# Health check script
#!/bin/bash
HEALTH_URL="http://localhost:8000/health"
RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" $HEALTH_URL)

if [ $RESPONSE -eq 200 ]; then
    echo "Service is healthy"
    exit 0
else
    echo "Service is unhealthy: $RESPONSE"
    exit 1
fi
```

## Troubleshooting

### Common Issues

#### 1. Database Connection Issues
```bash
# Check PostgreSQL status
docker-compose ps postgres
docker-compose logs postgres

# Test connection
psql postgresql://postgres:password@localhost:5432/embeddings_db
```

#### 2. Import Errors
```bash
# Fix Python path
export PYTHONPATH="${PYTHONPATH}:/path/to/rest_embed"

# Install missing dependencies
pip install -r requirements.txt
```

#### 3. Provider API Issues
```bash
# Test OpenAI connection
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
     https://api.openai.com/v1/models

# Test Ollama connection
curl http://localhost:11434/api/tags
```

#### 4. Performance Issues
- Check database connection pool size
- Monitor embedding provider response times
- Review query performance dengan EXPLAIN
- Consider adding caching layer

### Debug Commands
```bash
# API logs
docker-compose logs -f api

# Database logs
docker-compose logs -f postgres

# Container status
docker-compose ps

# Resource usage
docker stats

# Network connectivity
docker-compose exec api ping postgres
```
