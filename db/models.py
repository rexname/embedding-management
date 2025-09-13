from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: Optional[str] = Field(None, pattern=r'^[^@]+@[^@]+\.[^@]+$')


class UserResponse(BaseModel):
    id: int
    username: str
    email: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1)
    file_name: Optional[str] = None
    file_type: Optional[str] = None
    file_size: Optional[int] = None
    uploaded_by: Optional[int] = None


class DocumentResponse(BaseModel):
    id: int
    title: str
    content: str
    file_name: Optional[str]
    file_type: Optional[str]
    file_size: Optional[int]
    uploaded_by: Optional[int]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EmbeddingCreate(BaseModel):
    document_id: int
    user_id: int
    model_name: str = Field(..., min_length=1)
    provider_name: str = Field(..., min_length=1)
    chunk_index: Optional[int] = None
    chunk_content: Optional[str] = None


class EmbeddingResponse(BaseModel):
    id: int
    document_id: int
    user_id: int
    model_name: str
    provider_name: str
    chunk_index: Optional[int] = None
    chunk_content: Optional[str] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class SimilaritySearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    limit: int = Field(5, ge=1, le=50)
    threshold: float = Field(0.7, ge=0.0, le=1.0)
    user_id: Optional[int] = None
    model_name: Optional[str] = None
    provider_name: Optional[str] = None


class SimilaritySearchResult(BaseModel):
    id: int
    title: str
    content: str
    similarity: float
    created_at: datetime
    embedding_info: Optional[dict] = None  # Contains user_id, model_name, provider_name


class SimilaritySearchResponse(BaseModel):
    results: List[SimilaritySearchResult]
    total: int
    search_metadata: dict  # Contains search parameters used
