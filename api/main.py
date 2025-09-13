from fastapi import FastAPI, HTTPException, Depends, Query, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import os
import logging
from datetime import datetime
from typing import List, Optional

from db.connection import db
from db.models import (
    DocumentCreate, 
    DocumentResponse, 
    SimilaritySearchRequest, 
    SimilaritySearchResponse,
    EmbeddingCreate
)
from api.schema import DocumentSchema, SearchSchema, HealthResponse, ErrorResponse
from api.crud import DocumentCRUD, EmbeddingCRUD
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
    description="""
    ## Document Embedding & Similarity Search API
    
    FastAPI service untuk document upload, embedding generation, dan semantic search 
    menggunakan PostgreSQL dengan pgvector extension.
    
    ### Key Features:
    - 📄 **Document Management**: Upload files atau create documents via JSON
    - 👥 **User Management**: Multi-user system dengan tracking
    - 🤖 **Automatic Embeddings**: Auto-generate vectors saat upload dokumen  
    - 🔍 **Similarity Search**: Semantic search dengan filtering capabilities
    - 📊 **Rich Metadata**: Track user, model, provider untuk setiap embedding
    - 🔌 **Multiple Providers**: OpenAI, Ollama, Mock providers
    
    ### Supported File Types:
    - Text files (.txt)
    - PDF documents (.pdf)
    - Word documents (.doc, .docx)
    
    ### Quick Start:
    1. Create user dengan `POST /users/`
    2. Upload document dengan `POST /documents/upload/`
    3. Search dengan `POST /search/similarity/`
    """,
    version="1.0.0",
    lifespan=lifespan,
    tags_metadata=[
        {
            "name": "Health",
            "description": "Service health monitoring and status checks"
        },
        {
            "name": "Users", 
            "description": "User management - create and retrieve user accounts"
        },
        {
            "name": "Documents",
            "description": "Document management - upload files, create documents, manage content"
        },
        {
            "name": "File Upload",
            "description": "File upload endpoints supporting various document formats"
        },
        {
            "name": "Embeddings",
            "description": "Embedding management - view and create vector embeddings"
        },
        {
            "name": "Search",
            "description": "Semantic similarity search with filtering capabilities"
        }
    ]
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


@app.get("/health", 
         response_model=HealthResponse,
         summary="Basic health check",
         description="Check if the API service is running",
         tags=["Health"])
async def health_check():
    """Basic health check endpoint"""
    return HealthResponse(
        status="healthy",
        message="Service is running",
        timestamp=datetime.now()
    )


@app.get("/health/detailed",
         summary="Detailed health check",
         description="Comprehensive health check including database connectivity and provider status",
         tags=["Health"])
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


@app.post("/documents/", 
          response_model=DocumentResponse,
          summary="Create document with embedding",
          description="Create a new document and automatically generate its embedding vector using the configured provider",
          tags=["Documents"])
async def create_document(document: DocumentSchema):
    """Create a new document with embedding"""
    try:
        # Generate embedding
        embedding = await embedding_provider.get_embedding(document.content)
        
        # Create document first
        doc_create = DocumentCreate(
            title=document.title, 
            content=document.content,
            uploaded_by=document.uploaded_by
        )
        doc_result = await DocumentCRUD.create_document(doc_create)
        
        # Create embedding for the document
        embedding_create = EmbeddingCreate(
            document_id=doc_result.id,
            user_id=document.uploaded_by,
            model_name=embedding_provider.__class__.__name__.replace('Provider', '').lower(),
            provider_name=embedding_provider.__class__.__name__.replace('EmbeddingProvider', '').lower()
        )
        await EmbeddingCRUD.create_embedding(embedding_create, embedding)
        
        logger.info(f"Created document with ID: {doc_result.id} and embedding")
        return doc_result
        
    except Exception as e:
        logger.error(f"Failed to create document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/documents/upload/", 
          response_model=dict,
          summary="Upload file and create embedding",
          description="Upload a file (text, PDF, Word), extract content, and automatically generate embedding vector",
          tags=["Documents", "File Upload"])
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    user_id: int = Form(...),
):
    """Upload a document file and create embedding"""
    try:
        # Validate file type
        allowed_types = ['text/plain', 'application/pdf', 'application/msword', 
                        'application/vnd.openxmlformats-officedocument.wordprocessingml.document']
        
        if file.content_type not in allowed_types:
            raise HTTPException(
                status_code=400, 
                detail=f"File type {file.content_type} not supported. Allowed: {allowed_types}"
            )
        
        # Read file content
        file_content = await file.read()
        file_size = len(file_content)
        
        # Extract text content based on file type
        if file.content_type == 'text/plain':
            content = file_content.decode('utf-8')
        elif file.content_type == 'application/pdf':
            try:
                import io
                import pdfplumber
                with pdfplumber.open(io.BytesIO(file_content)) as pdf:
                    raw_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
                import re
                content = re.sub(r'\s+', ' ', raw_text).strip()
                if not content:
                    content = f"PDF file uploaded: {file.filename}. No extractable text found."
            except Exception as e:
                content = f"PDF file uploaded: {file.filename}. Failed to extract text: {e}"
                logger.warning(f"PDF content extraction failed for file: {file.filename} - {e}")
        else:
            # For other document types, try to extract text with error handling
            try:
                content = file_content.decode('utf-8')
            except UnicodeDecodeError:
                content = f"Binary file uploaded: {file.filename}. Content extraction not supported for this file type."
                logger.warning(f"Cannot decode file as UTF-8: {file.filename}")
        
        # Use filename as title if not provided
        document_title = title if title else file.filename or "Uploaded Document"
        
        # Chunking content (500 char per chunk)
        chunk_size = 500
        chunks = [content[i:i+chunk_size] for i in range(0, len(content), chunk_size)]

        # Create document
        doc_create = DocumentCreate(
            title=document_title,
            content=content,
            file_name=file.filename,
            file_type=file.content_type,
            file_size=file_size,
            uploaded_by=user_id
        )
        doc_result = await DocumentCRUD.create_document(doc_create)

            # Generate embedding per chunk secara paralel
        import asyncio
        embedding_tasks = [
            embedding_provider.get_embedding(chunk)
            for chunk in chunks
        ]
        embeddings = await asyncio.gather(*embedding_tasks)

        # Save embeddings to database
        for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            embedding_create = EmbeddingCreate(
                document_id=doc_result.id,
                user_id=user_id,
                model_name=embedding_provider.__class__.__name__.replace('Provider', '').lower(),
                provider_name=embedding_provider.__class__.__name__.replace('EmbeddingProvider', '').lower(),
                chunk_index=idx,
                chunk_content=chunk
            )
            await EmbeddingCRUD.create_embedding(embedding_create, embedding)

        logger.info(f"Uploaded and processed file: {file.filename}, Document ID: {doc_result.id}, Chunks: {len(chunks)}")

        return {
            "message": "File uploaded and processed successfully",
            "document_id": doc_result.id,
            "file_info": {
                "filename": file.filename,
                "content_type": file.content_type,
                "size": file_size,
                "title": document_title,
                "chunks": len(chunks)
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to upload document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents/{document_id}", 
         response_model=DocumentResponse,
         summary="Get document by ID",
         description="Retrieve a specific document by its ID",
         tags=["Documents"])
async def get_document(document_id: int):
    """Get document by ID"""
    try:
        
        # Ambil user_id dari query parameter (atau bisa dari auth/session jika sudah ada)
        import inspect
        frame = inspect.currentframe()
        args, _, _, values = inspect.getargvalues(frame)
        user_id = values.get('user_id', None)
        document = await DocumentCRUD.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        if user_id is not None and document.uploaded_by != user_id:
            raise HTTPException(status_code=403, detail="Forbidden: You do not have access to this document")
        return document
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents/", 
         response_model=List[DocumentResponse],
         summary="List documents with pagination",
         description="Get a paginated list of all documents in the system",
         tags=["Documents"])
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


@app.delete("/documents/{document_id}",
           summary="Delete document",
           description="Delete a document and all its associated embeddings",
           tags=["Documents"])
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


# User Management Endpoints
@app.post("/users/", 
          response_model=dict,
          summary="Create new user",
          description="Create a new user account for document management",
          tags=["Users"])
async def create_user(username: str = Form(...), email: Optional[str] = Form(None)):
    """Create a new user"""
    try:
        from db.models import UserCreate, UserResponse
        from api.crud import UserCRUD
        
        user_create = UserCreate(username=username, email=email)
        user_result = await UserCRUD.create_user(user_create)
        
        logger.info(f"Created user with ID: {user_result.id}")
        return {
            "message": "User created successfully",
            "user": {
                "id": user_result.id,
                "username": user_result.username,
                "email": user_result.email,
                "created_at": user_result.created_at
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to create user: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/users/{user_id}",
         summary="Get user by ID", 
         description="Retrieve user information by user ID",
         tags=["Users"])
async def get_user(user_id: int):
    """Get user by ID"""
    try:
        from api.crud import UserCRUD
        
        user = await UserCRUD.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "created_at": user.created_at
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Embedding Management Endpoints
@app.get("/documents/{document_id}/embeddings/",
         summary="Get document embeddings",
         description="Get all embedding vectors and metadata for a specific document",
         tags=["Embeddings"])
async def get_document_embeddings(document_id: int):
    """Get all embeddings for a document"""
    try:
        embeddings = await EmbeddingCRUD.get_document_embeddings(document_id)
        return {
            "document_id": document_id,
            "embeddings": [
                {
                    "id": emb.id,
                    "user_id": emb.user_id,
                    "model_name": emb.model_name,
                    "provider_name": emb.provider_name,
                    "is_active": emb.is_active,
                    "created_at": emb.created_at
                }
                for emb in embeddings
            ]
        }
        
    except Exception as e:
        logger.error(f"Failed to get embeddings for document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/documents/{document_id}/embeddings/",
          summary="Create document embedding",
          description="Generate a new embedding vector for an existing document with specified model/provider",
          tags=["Embeddings"])
async def create_document_embedding(
    document_id: int,
    user_id: int = Form(...),
    model_name: Optional[str] = Form(None),
    provider_name: Optional[str] = Form(None)
):
    """Create a new embedding for existing document"""
    try:
        # Get document first
        document = await DocumentCRUD.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Generate embedding
        embedding = await embedding_provider.get_embedding(document.content)
        
        # Use current provider info if not specified
        final_model_name = model_name or embedding_provider.__class__.__name__.replace('Provider', '').lower()
        final_provider_name = provider_name or embedding_provider.__class__.__name__.replace('EmbeddingProvider', '').lower()
        
        # Create embedding
        embedding_create = EmbeddingCreate(
            document_id=document_id,
            user_id=user_id,
            model_name=final_model_name,
            provider_name=final_provider_name
        )
        embedding_result = await EmbeddingCRUD.create_embedding(embedding_create, embedding)
        
        logger.info(f"Created embedding for document {document_id}")
        return {
            "message": "Embedding created successfully",
            "embedding": {
                "id": embedding_result.id,
                "document_id": embedding_result.document_id,
                "user_id": embedding_result.user_id,
                "model_name": embedding_result.model_name,
                "provider_name": embedding_result.provider_name,
                "created_at": embedding_result.created_at
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create embedding for document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/search/similarity/", 
         response_model=SimilaritySearchResponse,
         summary="Pencarian kemiripan dokumen",
         description="Cari dokumen yang mirip dengan teks query menggunakan vektor embedding. Query dikirim lewat parameter 'query'. Bisa difilter dengan document_id jika ingin membatasi ke dokumen tertentu. Limit dan threshold tetap di query string.",
         tags=["Search"])
async def similarity_search(
    query: str = Query(..., description="Teks query untuk pencarian kemiripan"),
    limit: int = Query(5, ge=1, le=50, description="Jumlah hasil maksimal"),
    threshold: float = Query(0.7, ge=0.0, le=1.0, description="Ambang batas skor kemiripan (0-1)"),
    document_id: Optional[int] = Query(None, description="Filter hanya ke dokumen dengan ID tertentu"),
    user_id: Optional[int] = Query(None, description="Filter hanya dokumen milik user tertentu")
):
    """
    Pencarian dokumen berdasarkan kemiripan vektor embedding.
    Query dikirim lewat parameter 'query'. Jika document_id diisi, hasil hanya dari dokumen tersebut.
    """
    try:
        # Generate query embedding
        query_embedding = await embedding_provider.get_embedding(query)

        # If document_id is provided, restrict search to that document only
        from api.crud import EmbeddingCRUD
        results = await EmbeddingCRUD.similarity_search(
            query_embedding,
            limit=limit,
            threshold=threshold,
            document_id=document_id,
            user_id=user_id
        )

        return SimilaritySearchResponse(
            results=results,
            total=len(results),
            search_metadata={
                "limit": limit,
                "threshold": threshold,
                "document_id": document_id,
                "provider": embedding_provider.__class__.__name__,
                "result_count": len(results)
            }
        )
    except Exception as e:
        logger.error(f"Failed to perform similarity search: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
