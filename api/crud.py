from typing import List, Optional
import logging
from datetime import datetime
from db.connection import db
from db.models import DocumentCreate, DocumentResponse, SimilaritySearchResult

logger = logging.getLogger(__name__)


class DocumentCRUD:
    @staticmethod
    async def create_document(document: DocumentCreate, embedding: List[float]) -> DocumentResponse:
        """Create a new document with embedding"""
        try:
            async with db.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    INSERT INTO documents (title, content, embedding)
                    VALUES ($1, $2, $3)
                    RETURNING id, title, content, created_at
                    """,
                    document.title, document.content, embedding
                )
                
                return DocumentResponse(
                    id=row['id'],
                    title=row['title'],
                    content=row['content'],
                    created_at=row['created_at']
                )
        except Exception as e:
            logger.error(f"Failed to create document: {e}")
            raise
    
    @staticmethod
    async def get_document(document_id: int) -> Optional[DocumentResponse]:
        """Get document by ID"""
        try:
            async with db.pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT id, title, content, created_at FROM documents WHERE id = $1",
                    document_id
                )
                
                if row:
                    return DocumentResponse(
                        id=row['id'],
                        title=row['title'],
                        content=row['content'],
                        created_at=row['created_at']
                    )
                return None
        except Exception as e:
            logger.error(f"Failed to get document {document_id}: {e}")
            raise
    
    @staticmethod
    async def list_documents(skip: int = 0, limit: int = 100) -> List[DocumentResponse]:
        """List documents with pagination"""
        try:
            async with db.pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT id, title, content, created_at 
                    FROM documents 
                    ORDER BY created_at DESC 
                    LIMIT $1 OFFSET $2
                    """,
                    limit, skip
                )
                
                return [
                    DocumentResponse(
                        id=row['id'],
                        title=row['title'],
                        content=row['content'],
                        created_at=row['created_at']
                    )
                    for row in rows
                ]
        except Exception as e:
            logger.error(f"Failed to list documents: {e}")
            raise
    
    @staticmethod
    async def delete_document(document_id: int) -> bool:
        """Delete document by ID"""
        try:
            async with db.pool.acquire() as conn:
                result = await conn.execute(
                    "DELETE FROM documents WHERE id = $1",
                    document_id
                )
                
                return result == "DELETE 1"
        except Exception as e:
            logger.error(f"Failed to delete document {document_id}: {e}")
            raise
    
    @staticmethod
    async def similarity_search(
        query_embedding: List[float], 
        limit: int = 5, 
        threshold: float = 0.7
    ) -> List[SimilaritySearchResult]:
        """Search for similar documents using vector similarity"""
        try:
            async with db.pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT id, title, content, created_at,
                           1 - (embedding <=> $1) as similarity
                    FROM documents
                    WHERE 1 - (embedding <=> $1) > $2
                    ORDER BY embedding <=> $1
                    LIMIT $3
                    """,
                    query_embedding, threshold, limit
                )
                
                return [
                    SimilaritySearchResult(
                        id=row['id'],
                        title=row['title'],
                        content=row['content'],
                        similarity=float(row['similarity']),
                        created_at=row['created_at']
                    )
                    for row in rows
                ]
        except Exception as e:
            logger.error(f"Failed to perform similarity search: {e}")
            raise
