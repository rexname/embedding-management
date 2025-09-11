from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class DocumentSchema(BaseModel):
    """Schema for document creation"""
    title: str = Field(..., description="Title of the document", max_length=255)
    content: str = Field(..., description="Content of the document")
    
    class Config:
        json_schema_extra = {
            "example": {
                "title": "Sample Document",
                "content": "This is a sample document content for embedding."
            }
        }


class SearchSchema(BaseModel):
    """Schema for similarity search"""
    query: str = Field(..., description="Search query text")
    limit: Optional[int] = Field(5, description="Maximum number of results", ge=1, le=50)
    threshold: Optional[float] = Field(0.7, description="Similarity threshold", ge=0.0, le=1.0)
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "search for similar documents",
                "limit": 5,
                "threshold": 0.7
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
