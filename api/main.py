from fastapi import FastAPI, HTTPException, Depends, Query, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from contextlib import asynccontextmanager
import os
import logging
from datetime import datetime
from typing import List, Optional

from db.connection import db
from db.models import (
    UserCreate,
    UserResponse,
    DocumentCreate, 
    DocumentResponse, 
    SimilaritySearchRequest, 
    SimilaritySearchResponse,
    EmbeddingCreate,
    EmbeddingCreateRequest
)
from api.schema import DocumentSchema, SearchSchema, HealthResponse, ErrorResponse
from api.crud import DocumentCRUD, EmbeddingCRUD, UserCRUD
from api.middleware import APIKeyMiddleware
from provider import get_embedding_provider
from utils.logging import setup_logging, get_logger
from config import settings

# Setup logging
setup_logging(settings.log_level)
logger = get_logger(__name__)

# Initialize embedding provider
embedding_provider = None

# Define API Key security scheme
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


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
    Document Embedding & Similarity Search API
    
    FastAPI service untuk document management, embedding generation, dan semantic search 
    menggunakan PostgreSQL dengan pgvector extension.
    
    Key Features:
    • Document Management: Create documents via JSON
    • User Management: Multi-user system dengan tracking
    • Automatic Embeddings: Auto-generate vectors untuk dokumen
    • Similarity Search: Semantic search dengan filtering capabilities
    • Rich Metadata: Track user, model, provider untuk setiap embedding
    • Multiple Providers: OpenAI, Ollama, Mock providers
    
    Quick Start:
    1. Create user dengan POST /users
    2. Create document dengan POST /documents  
    3. Search dengan POST /search/similarity
    
    Authentication: All endpoints require X-API-Key header. Click the Authorize button above.
    """,
    version="1.0.0",
    lifespan=lifespan,
    # Security scheme untuk X-API-Key
    openapi_tags=[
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
            "description": "Document management - create documents, manage content"
        },
        {
            "name": "Embeddings",
            "description": "Embedding management - view and create vector embeddings"
        },
        {
            "name": "Search",
            "description": "Semantic similarity search with filtering capabilities"
        }
    ],
    # Add security scheme
    openapi_components={
        "securitySchemes": {
            "X-API-Key": {
                "type": "apiKey",
                "in": "header",
                "name": "X-API-Key",
                "description": "API Key for authentication. Use your secret API key in the X-API-Key header."
            }
        }
    },
    # Apply security globally
    openapi_security=[{"X-API-Key": []}]
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add API Key middleware
app.add_middleware(APIKeyMiddleware)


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




@app.post("/documents/upload", 
          response_model=dict,
          summary="Upload file and create embedding",
          description="""
          Upload a file (text, PDF, Word), extract content, and automatically generate embedding vector.
          
          Content-Type: multipart/form-data
          
          Form Fields:
          • file: File to upload (required)
          • user_id: ID of the user uploading (required)  
          • title: Optional title for the document
          
          Supported file types: .txt, .pdf, .doc, .docx
          """,
          tags=["Documents"])
async def upload_document(
    file: UploadFile = File(..., description="File to upload (text, PDF, Word)"),
    title: Optional[str] = Form(None, description="Optional title for the document"),
    user_id: int = Form(..., description="ID of the user uploading the document"),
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


@app.post("/documents",
          response_model=dict,
          summary="Create document from JSON",
          description="Create a new document with content provided as JSON",
          tags=["Documents"])
async def create_document(document_data: DocumentCreate):
    """Create a new document from JSON data"""
    try:
        # Create document
        doc_result = await DocumentCRUD.create_document(document_data)
        
        # Generate embedding if we have content
        if document_data.content and embedding_provider:
            # Chunking content (500 char per chunk)
            chunk_size = 500
            chunks = [document_data.content[i:i+chunk_size] for i in range(0, len(document_data.content), chunk_size)]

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
                    user_id=document_data.uploaded_by or 0,
                    model_name=embedding_provider.__class__.__name__.replace('Provider', '').lower(),
                    provider_name=embedding_provider.__class__.__name__.replace('EmbeddingProvider', '').lower(),
                    chunk_index=idx,
                    chunk_content=chunk
                )
                await EmbeddingCRUD.create_embedding(embedding_create, embedding)
        
        logger.info(f"Created document with ID: {doc_result.id}")
        return {
            "message": "Document created successfully",
            "document": {
                "id": doc_result.id,
                "title": doc_result.title,
                "content": doc_result.content,
                "created_at": doc_result.created_at
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to create document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents", 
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
@app.post("/users", 
          response_model=dict,
          summary="Create new user",
          description="Create a new user account for document management",
          tags=["Users"],
          responses={
              200: {
                  "description": "User created successfully",
                  "content": {
                      "application/json": {
                          "example": {
                              "message": "User created successfully",
                              "user": {
                                  "id": 1,
                                  "username": "john_doe",
                                  "email": "john@example.com",
                                  "created_at": "2025-09-14T10:00:00Z"
                              }
                          }
                      }
                  }
              }
          })
async def create_user(user_data: UserCreate):
    """Create a new user"""
    try:
        user_result = await UserCRUD.create_user(user_data)
        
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


@app.get("/users",
         response_model=List[dict],
         summary="Get all users",
         description="Retrieve all users with pagination",
         tags=["Users"])
async def get_all_users(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0)
):
    """Get all users with pagination"""
    try:
        users = await UserCRUD.get_all_users(limit=limit, offset=offset)
        return [
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "created_at": user.created_at
            }
            for user in users
        ]
    except Exception as e:
        logger.error(f"Failed to get all users: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/users/{user_id}",
         response_model=dict,
         summary="Update user",
         description="Update user information by ID",
         tags=["Users"])
async def update_user(user_id: int, user_data: UserCreate):
    """Update user information"""
    try:
        updated_user = await UserCRUD.update_user(user_id, user_data)
        if not updated_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        logger.info(f"Updated user with ID: {user_id}")
        return {
            "message": "User updated successfully",
            "user": {
                "id": updated_user.id,
                "username": updated_user.username,
                "email": updated_user.email,
                "created_at": updated_user.created_at
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/users/{user_id}",
            response_model=dict,
            summary="Delete user",
            description="Delete user by ID",
            tags=["Users"])
async def delete_user(user_id: int):
    """Delete user by ID"""
    try:
        deleted = await UserCRUD.delete_user(user_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="User not found")
        
        logger.info(f"Deleted user with ID: {user_id}")
        return {"message": "User deleted successfully", "user_id": user_id}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Embedding Management Endpoints
@app.get("/documents/{document_id}/embeddings",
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


@app.post("/documents/{document_id}/embeddings",
          summary="Create document embedding",
          description="Generate a new embedding vector for an existing document with specified model/provider",
          tags=["Embeddings"])
async def create_document_embedding(
    document_id: int,
    embedding_request: EmbeddingCreateRequest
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
        final_model_name = embedding_request.model_name or embedding_provider.__class__.__name__.replace('Provider', '').lower()
        final_provider_name = embedding_request.provider_name or embedding_provider.__class__.__name__.replace('EmbeddingProvider', '').lower()
        
        # Create embedding
        embedding_create = EmbeddingCreate(
            document_id=document_id,
            user_id=embedding_request.user_id,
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


@app.delete("/embeddings/{embedding_id}",
            summary="Delete specific embedding",
            description="Delete a specific embedding by its ID",
            tags=["Embeddings"])
async def delete_embedding(embedding_id: int):
    """Delete a specific embedding"""
    try:
        # Check if embedding exists
        embedding = await EmbeddingCRUD.get_embedding(embedding_id)
        if not embedding:
            raise HTTPException(status_code=404, detail="Embedding not found")
        
        # Delete embedding
        success = await EmbeddingCRUD.delete_embedding(embedding_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete embedding")
        
        logger.info(f"Deleted embedding {embedding_id}")
        return {
            "message": "Embedding deleted successfully",
            "embedding_id": embedding_id,
            "document_id": embedding.document_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete embedding {embedding_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/documents/{document_id}/embeddings",
            summary="Delete document embeddings",
            description="""
            Delete embeddings for a specific document with optional filtering.
            
            Query Parameters:
            • user_id: Delete only embeddings created by specific user
            • model_name: Delete only embeddings from specific model
            • provider_name: Delete only embeddings from specific provider
            
            Without filters, deletes ALL embeddings for the document.
            """,
            tags=["Embeddings"])
async def delete_document_embeddings(
    document_id: int,
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    model_name: Optional[str] = Query(None, description="Filter by model name"), 
    provider_name: Optional[str] = Query(None, description="Filter by provider name")
):
    """Delete embeddings for a document with optional filtering"""
    try:
        # Check if document exists
        document = await DocumentCRUD.get_document(document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Delete embeddings with filters
        deleted_count = await EmbeddingCRUD.delete_document_embeddings(
            document_id=document_id,
            user_id=user_id,
            model_name=model_name,
            provider_name=provider_name
        )
        
        if deleted_count == 0:
            return {
                "message": "No embeddings found matching the criteria",
                "document_id": document_id,
                "deleted_count": 0
            }
        
        logger.info(f"Deleted {deleted_count} embeddings for document {document_id}")
        return {
            "message": f"Successfully deleted {deleted_count} embeddings",
            "document_id": document_id,
            "deleted_count": deleted_count,
            "filters": {
                "user_id": user_id,
                "model_name": model_name,
                "provider_name": provider_name
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete embeddings for document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/embeddings/{embedding_id}/toggle",
         summary="Toggle embedding status",
         description="Activate or deactivate an embedding (affects search results)",
         tags=["Embeddings"])
async def toggle_embedding_status(
    embedding_id: int,
    is_active: bool = Query(..., description="Set embedding active status")
):
    """Toggle embedding active status"""
    try:
        # Check if embedding exists
        embedding = await EmbeddingCRUD.get_embedding(embedding_id)
        if not embedding:
            raise HTTPException(status_code=404, detail="Embedding not found")
        
        # Toggle status
        success = await EmbeddingCRUD.toggle_embedding_status(embedding_id, is_active)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update embedding status")
        
        status_text = "activated" if is_active else "deactivated"
        logger.info(f"Embedding {embedding_id} {status_text}")
        
        return {
            "message": f"Embedding {status_text} successfully",
            "embedding_id": embedding_id,
            "is_active": is_active,
            "document_id": embedding.document_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to toggle embedding {embedding_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/search/similarity",
          response_model=SimilaritySearchResponse,
          summary="Similarity search with JSON",
          description="Search for similar documents using vector embeddings with JSON request body",
          tags=["Search"],
          responses={
              200: {
                  "description": "Search results returned successfully",
                  "content": {
                      "application/json": {
                          "example": {
                              "results": [
                                  {
                                      "id": 1,
                                      "title": "AI Research Paper",
                                      "content": "This paper discusses artificial intelligence and machine learning approaches...",
                                      "similarity": 0.95,
                                      "created_at": "2025-09-14T09:30:00Z",
                                      "embedding_info": {
                                          "user_id": 1,
                                          "model_name": "gpt-5-mini",
                                          "provider_name": "modelslab"
                                      }
                                  },
                                  {
                                      "id": 2,
                                      "title": "ML Tutorial",
                                      "content": "Introduction to machine learning concepts and algorithms...",
                                      "similarity": 0.87,
                                      "created_at": "2025-09-14T08:15:00Z",
                                      "embedding_info": {
                                          "user_id": 2,
                                          "model_name": "gpt-5-mini", 
                                          "provider_name": "modelslab"
                                      }
                                  }
                              ],
                              "total": 2,
                              "search_metadata": {
                                  "query": "artificial intelligence machine learning",
                                  "limit": 10,
                                  "threshold": 0.8,
                                  "user_id": 1,
                                  "model_name": "gpt-5-mini",
                                  "provider_name": "modelslab"
                              }
                          }
                      }
                  }
              }
          })
async def similarity_search_json(search_request: SimilaritySearchRequest):
    """Search for similar documents using JSON request"""
    try:
        # Generate query embedding
        query_embedding = await embedding_provider.get_embedding(search_request.query)
        
        # Perform similarity search
        from api.crud import EmbeddingCRUD
        results = await EmbeddingCRUD.similarity_search(
            query_embedding=query_embedding,
            limit=search_request.limit,
            threshold=search_request.threshold,
            user_id=search_request.user_id,
            model_name=search_request.model_name,
            provider_name=search_request.provider_name
        )
        
        response = SimilaritySearchResponse(
            results=results,
            total=len(results),
            search_metadata={
                "query": search_request.query,
                "limit": search_request.limit,
                "threshold": search_request.threshold,
                "user_id": search_request.user_id,
                "model_name": search_request.model_name,
                "provider_name": search_request.provider_name
            }
        )
        
        logger.info(f"Similarity search completed: {len(results)} results")
        return response
        
    except Exception as e:
        logger.error(f"Failed to perform similarity search: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/search/similarity", 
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
