"""
Custom FastAPI documentation configuration
"""

from fastapi.openapi.utils import get_openapi


def custom_openapi(app):
    """Generate custom OpenAPI schema"""
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="REST Embedding API",
        version="1.0.0",
        description="""
        ## REST API untuk Document Embedding dan Similarity Search
        
        API ini menyediakan layanan untuk:
        - 📝 Upload dan manage documents
        - 🔍 Vector similarity search menggunakan embeddings
        - 🤖 Support multiple embedding providers (OpenAI, Ollama)
        - 📊 Real-time document analysis
        
        ### Supported Embedding Providers
        - **OpenAI**: text-embedding-ada-002 model
        - **Ollama**: Local embedding models (nomic-embed-text, dll)
        
        ### Vector Database
        - PostgreSQL dengan pgvector extension
        - Cosine similarity untuk search
        - Optimized indexing untuk performance
        
        ### Authentication
        Saat ini API tidak memerlukan authentication, namun untuk production
        sebaiknya implement API keys atau OAuth.
        """,
        routes=app.routes,
    )
    
    # Add custom tags
    openapi_schema["tags"] = [
        {
            "name": "Health",
            "description": "Health check endpoints"
        },
        {
            "name": "Documents",
            "description": "Document management operations"
        },
        {
            "name": "Search",
            "description": "Vector similarity search operations"
        }
    ]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema
