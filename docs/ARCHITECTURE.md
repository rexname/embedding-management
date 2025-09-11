# Architecture Guide

## System Overview

REST Embedding API adalah document embedding service yang dibangun dengan arsitektur modular untuk scalability dan maintainability.

## High-Level Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Client Apps   │    │   Load Balancer │    │   Monitoring    │
│  (Web, Mobile)  │────│   (Optional)    │────│  (Prometheus)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                   ┌─────────────────┐
                   │  FastAPI App    │
                   │  (api/main.py)  │
                   └─────────────────┘
                            │
         ┌──────────────────┼──────────────────┐
         │                  │                  │
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│ Embedding       │ │   PostgreSQL    │ │   File Storage  │
│ Providers       │ │  + pgvector     │ │   (Optional)    │
│ (OpenAI/Ollama) │ │                 │ │                 │
└─────────────────┘ └─────────────────┘ └─────────────────┘
```

## Core Components

### 1. FastAPI Application (`api/main.py`)
- **Responsibility**: HTTP request handling, routing, middleware
- **Key Features**:
  - Automatic OpenAPI documentation
  - CORS middleware
  - Global exception handling
  - Application lifespan management

### 2. Database Layer (`db/`)
- **Connection Pool** (`db/connection.py`):
  - AsyncPG connection pooling
  - Auto-initialization of pgvector extension
  - Health check integration
  
- **Models** (`db/models.py`):
  - Pydantic models untuk data validation
  - Response schemas dengan type hints
  - Configuration untuk serialization

- **Schema** (`db/init.sql`):
  - PostgreSQL tables dengan proper indexing
  - pgvector extension untuk similarity search
  - Foreign key relationships

### 3. CRUD Operations (`api/crud.py`)
- **Separation of Concerns**: Satu CRUD class per entity
- **Connection Management**: Consistent pool acquisition pattern
- **Error Handling**: Structured logging dan exception handling
- **Async/Await**: Full async support untuk scalability

### 4. Provider Pattern (`provider/`)
- **Abstraction**: Common interface untuk semua embedding providers
- **Factory Pattern**: Dynamic provider loading via configuration
- **Graceful Degradation**: Fallback ke MockProvider jika real provider gagal
- **Extensibility**: Mudah menambah provider baru

### 5. Schema Validation (`api/schema.py`)
- **Pydantic Schemas**: Input validation dan serialization
- **OpenAPI Integration**: Automatic API documentation
- **Type Safety**: Full type hints untuk IDE support

## Data Flow

### Document Upload Flow
```
1. Client → POST /documents/upload/
2. FastAPI → Validate file type & size
3. FastAPI → Extract text content
4. FastAPI → Generate embedding via Provider
5. CRUD → Save document to database
6. CRUD → Save embedding with metadata
7. FastAPI → Return success response
```

### Similarity Search Flow
```
1. Client → POST /search/similarity/
2. FastAPI → Validate search parameters
3. FastAPI → Generate query embedding
4. CRUD → Execute pgvector similarity query
5. CRUD → Apply filters (user, model, provider)
6. CRUD → Return ranked results
7. FastAPI → Format response with metadata
```

## Database Design

### Table Relationships
```sql
users (1) ──→ (N) documents.uploaded_by
users (1) ──→ (N) embeddings.user_id
documents (1) ──→ (N) embeddings.document_id
```

### Key Design Decisions

1. **Separation of Documents & Embeddings**:
   - Allows multiple embeddings per document
   - Different users can embed same document
   - Supports multiple models/providers per document

2. **Rich Metadata Tracking**:
   - `model_name`: Track which AI model generated embedding
   - `provider_name`: Track which service (OpenAI, Ollama, etc.)
   - `user_id`: Track who created the embedding
   - `is_active`: Soft enable/disable functionality

3. **Indexing Strategy**:
   - Vector indexes untuk similarity search (ivfflat)
   - Composite indexes untuk filtering
   - Foreign key indexes untuk joins

## Embedding Provider Architecture

### Interface Design
```python
class EmbeddingProvider:
    async def get_embedding(self, text: str) -> List[float]:
        """Generate embedding for text"""
        pass
```

### Provider Implementation
```python
class OpenAIProvider(EmbeddingProvider):
    def __init__(self, api_key: str, model: str = "text-embedding-ada-002"):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
    
    async def get_embedding(self, text: str) -> List[float]:
        response = await self.client.embeddings.create(
            input=text, model=self.model
        )
        return response.data[0].embedding
```

### Factory Pattern
```python
def get_embedding_provider() -> EmbeddingProvider:
    provider_type = settings.embedding_provider.lower()
    
    try:
        if provider_type == "openai":
            return OpenAIProvider(settings.openai_api_key)
        elif provider_type == "ollama":
            return OllamaProvider(settings.ollama_base_url)
        else:
            logger.warning(f"Unknown provider: {provider_type}")
            return MockEmbeddingProvider()
    except Exception as e:
        logger.error(f"Failed to initialize {provider_type}: {e}")
        return MockEmbeddingProvider()
```

## Error Handling Strategy

### 1. Application Level
- Global exception handler di FastAPI
- Structured error responses
- HTTP status code mapping

### 2. Database Level
- Connection pool error handling
- Transaction rollback pada error
- Graceful degradation

### 3. Provider Level
- Fallback ke MockProvider
- Retry logic untuk network issues
- Rate limiting awareness

## Security Considerations

### Current Implementation
- No authentication (development setup)
- CORS enabled untuk all origins
- Environment variable untuk credentials
- SQL injection protection via parameterized queries

### Production Recommendations
1. **Authentication**: JWT tokens atau API keys
2. **Authorization**: Role-based access control
3. **Rate Limiting**: Per-user atau per-IP limits
4. **HTTPS**: TLS encryption untuk all endpoints
5. **Secrets Management**: Dedicated secret store
6. **Input Validation**: File size limits, content scanning

## Scalability Patterns

### Current Architecture
- Async/await untuk concurrency
- Connection pooling untuk database
- Stateless application design

### Scaling Strategies

1. **Horizontal Scaling**:
   - Multiple FastAPI instances behind load balancer
   - Database connection pool tuning
   - Embedding provider rate limiting

2. **Caching Layer**:
   - Redis untuk frequently accessed embeddings
   - CDN untuk static documentation
   - Query result caching

3. **Database Optimization**:
   - Read replicas untuk search queries
   - Partitioning untuk large embedding tables
   - Vector index tuning

4. **Microservices Split**:
   - Separate embedding service
   - Dedicated search service
   - User management service

## Monitoring & Observability

### Health Checks
```python
# Basic health
GET /health → {"status": "healthy"}

# Detailed health  
GET /health/detailed → {
    "database": "connected",
    "embedding_provider": "openai_ready",
    "disk_space": "available"
}
```

### Logging Strategy
- Structured logging dengan JSON format
- Request/response logging
- Performance metrics
- Error tracking dengan stack traces

### Metrics to Track
- Request latency per endpoint
- Database connection pool usage
- Embedding generation time
- Search query performance
- Error rates per component

## Development Workflow

### Local Development
```bash
# 1. Start dependencies
docker-compose up -d postgres

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run development server
uvicorn api.main:app --reload

# 4. Run tests
pytest tests/
```

### Docker Development
```bash
# Full stack
docker-compose up --build

# Watch logs
docker-compose logs -f api
```

### Testing Strategy
- Unit tests untuk individual components
- Integration tests untuk database operations
- End-to-end tests untuk complete workflows
- Load testing untuk performance validation

## Extension Points

### Adding New Providers
1. Implement `EmbeddingProvider` interface
2. Add provider class di `provider/` directory
3. Update factory function di `provider/__init__.py`
4. Add configuration variables
5. Update documentation

### Adding New Endpoints
1. Define Pydantic schemas di `api/schema.py`
2. Add CRUD operations di `api/crud.py`
3. Create endpoint di `api/main.py`
4. Update OpenAPI documentation
5. Add tests

### Database Schema Changes
1. Update `db/init.sql`
2. Create migration script
3. Update Pydantic models
4. Update CRUD operations
5. Test backwards compatibility
