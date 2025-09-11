from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class DocumentCreate(BaseModel):
    title: str
    content: str


class DocumentResponse(BaseModel):
    id: int
    title: str
    content: str
    embedding: Optional[List[float]] = None
    created_at: datetime

    class Config:
        from_attributes = True


class SimilaritySearchRequest(BaseModel):
    query: str
    limit: int = 5
    threshold: float = 0.7


class SimilaritySearchResult(BaseModel):
    id: int
    title: str
    content: str
    similarity: float
    created_at: datetime


class SimilaritySearchResponse(BaseModel):
    results: List[SimilaritySearchResult]
    total: int
