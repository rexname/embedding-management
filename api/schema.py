from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class UserSchema(BaseModel):
    """Schema for user creation"""
    username: str = Field(..., description="Username", min_length=3, max_length=100)
    email: Optional[str] = Field(None, description="Email address")
    
    class Config:
        json_schema_extra = {
            "example": {
                "username": "john_doe",
                "email": "john@example.com"
            }
        }


class DocumentSchema(BaseModel):
    """Schema for document creation"""
    title: str = Field(..., description="Title of the document", max_length=255)
    content: str = Field(..., description="Content of the document")
    uploaded_by: int = Field(..., description="User ID who uploads the document")
    
    class Config:
        json_schema_extra = {
            "example": {
                "title": "Sample Document",
                "content": "This is a sample document content for embedding.",
                "uploaded_by": 1
            }
        }


class EmbeddingSchema(BaseModel):
    """Schema for embedding creation"""
    document_id: int = Field(..., description="Document ID to embed")
    user_id: int = Field(..., description="User ID who creates the embedding")
    model_name: str = Field(..., description="Model name used for embedding")
    provider_name: str = Field(..., description="Provider name (openai, ollama, etc)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": 1,
                "user_id": 1,
                "model_name": "text-embedding-ada-002",
                "provider_name": "openai"
            }
        }


class SearchSchema(BaseModel):
    """Schema for similarity search"""
    query: str = Field(..., description="Search query text")
    limit: Optional[int] = Field(5, description="Maximum number of results", ge=1, le=50)
    threshold: Optional[float] = Field(0.7, description="Similarity threshold", ge=0.0, le=1.0)
    user_id: Optional[int] = Field(None, description="Filter by user ID")
    model_name: Optional[str] = Field(None, description="Filter by model name")
    provider_name: Optional[str] = Field(None, description="Filter by provider name")
    id: Optional[int] = Field(None, description="Filter by result ID")
    document_id: Optional[int] = Field(None, description="Filter by document ID")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "search for similar documents",
                "limit": 5,
                "threshold": 0.7,
                "user_id": 1,
                "model_name": "text-embedding-ada-002",
                "id": 123,
                "document_id": 456
            }
        }


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    message: str
    timestamp: datetime


class ErrorResponse(BaseModel):
    """Error response schema"""
    error: str
    detail: str
    timestamp: datetime


class FileUploadResponse(BaseModel):
    """Response for file upload"""
    message: str
    document_id: int
    file_info: dict
