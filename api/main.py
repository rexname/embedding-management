from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import os
import logging
from datetime import datetime
from typing import List

from db.connection import db
from db.models import (
    DocumentCreate, 
    DocumentResponse, 
    SimilaritySearchRequest, 
    SimilaritySearchResponse
)
from api.schema import DocumentSchema, SearchSchema, HealthResponse, ErrorResponse
from api.crud import DocumentCRUD
from provider import get_embedding_provider
from utils.logging import setup_logging, get_logger
from config import settings

# Setup logging
setup_logging(settings.log_level)
logger = get_logger(__name__)

# Initialize embedding provider
embedding_provider = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    global embedding_provider
    
    # Startup
    try:
        await db.connect()
        embedding_provider = get_embedding_provider()
        logger.info("Application startup completed")
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        raise
    
    yield
    
    # Shutdown
    try:
        await db.disconnect()
        logger.info("Application shutdown completed")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


app = FastAPI(
    title="REST Embedding API",
    description="API service untuk document embedding dan similarity search menggunakan PostgreSQL dengan pgvector",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal Server Error",
            detail=str(exc),
            timestamp=datetime.now()
        ).dict()
    )


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Basic health check endpoint"""
    return HealthResponse(
        status="healthy",
        message="Service is running",
        timestamp=datetime.now()
    )


@app.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check with component status"""
    try:
        from utils.health import health_checker
        health_status = await health_checker.run_all_checks()
        return health_status
    except Exception as e:
        logger.error(f"Detailed health check failed: {e}")
        return {
            "overall_status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@app.post("/documents/", response_model=DocumentResponse)
async def create_document(document: DocumentSchema):
    """Create a new document with embedding"""
    try:
        # Generate embedding
        embedding = await embedding_provider.get_embedding(document.content)
        
        # Create document
        doc_create = DocumentCreate(title=document.title, content=document.content)
        result = await DocumentCRUD.create_document(doc_create, embedding)
        
        logger.info(f"Created document with ID: {result.id}")
        return result
        
    except Exception as e:
        logger.error(f"Failed to create document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: int):
    """Get document by ID"""
    try:
        document = await DocumentCRUD.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        return document
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents/", response_model=List[DocumentResponse])
async def list_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    """List documents with pagination"""
    try:
        documents = await DocumentCRUD.list_documents(skip=skip, limit=limit)
        return documents
        
    except Exception as e:
        logger.error(f"Failed to list documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/documents/{document_id}")
async def delete_document(document_id: int):
    """Delete document by ID"""
    try:
        success = await DocumentCRUD.delete_document(document_id)
        if not success:
            raise HTTPException(status_code=404, detail="Document not found")
        
        return {"message": "Document deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/search/similarity/", response_model=SimilaritySearchResponse)
async def similarity_search(request: SearchSchema):
    """Search for similar documents"""
    try:
        # Generate query embedding
        query_embedding = await embedding_provider.get_embedding(request.query)
        
        # Perform similarity search
        results = await DocumentCRUD.similarity_search(
            query_embedding, 
            limit=request.limit, 
            threshold=request.threshold
        )
        
        return SimilaritySearchResponse(
            results=results,
            total=len(results)
        )
        
    except Exception as e:
        logger.error(f"Failed to perform similarity search: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
