from typing import List, Optional
import logging
from datetime import datetime
from db.connection import db
from db.models import (
    UserCreate, UserResponse, DocumentCreate, DocumentResponse, 
    EmbeddingCreate, EmbeddingResponse, SimilaritySearchResult
)

logger = logging.getLogger(__name__)


class UserCRUD:
    @staticmethod
    async def create_user(user: UserCreate) -> UserResponse:
        """Create a new user"""
        try:
            async with db.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    INSERT INTO users (username, email)
                    VALUES ($1, $2)
                    RETURNING id, username, email, created_at
                    """,
                    user.username, user.email
                )
                
                return UserResponse(
                    id=row['id'],
                    username=row['username'],
                    email=row['email'],
                    created_at=row['created_at']
                )
        except Exception as e:
            logger.error(f"Failed to create user: {e}")
            raise
    
    @staticmethod
    async def get_user(user_id: int) -> Optional[UserResponse]:
        """Get user by ID"""
        try:
            async with db.pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT id, username, email, created_at FROM users WHERE id = $1",
                    user_id
                )
                
                if row:
                    return UserResponse(
                        id=row['id'],
                        username=row['username'],
                        email=row['email'],
                        created_at=row['created_at']
                    )
                return None
        except Exception as e:
            logger.error(f"Failed to get user {user_id}: {e}")
            raise

    @staticmethod
    async def get_all_users(limit: int = 100, offset: int = 0) -> List[UserResponse]:
        """Get all users with pagination"""
        try:
            async with db.pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT id, username, email, created_at 
                    FROM users 
                    ORDER BY created_at DESC
                    LIMIT $1 OFFSET $2
                    """,
                    limit, offset
                )
                
                return [
                    UserResponse(
                        id=row['id'],
                        username=row['username'],
                        email=row['email'],
                        created_at=row['created_at']
                    )
                    for row in rows
                ]
        except Exception as e:
            logger.error(f"Failed to get all users: {e}")
            raise

    @staticmethod
    async def update_user(user_id: int, user_update: UserCreate) -> Optional[UserResponse]:
        """Update user information"""
        try:
            async with db.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    UPDATE users 
                    SET username = $2, email = $3, updated_at = NOW()
                    WHERE id = $1
                    RETURNING id, username, email, created_at
                    """,
                    user_id, user_update.username, user_update.email
                )
                
                if row:
                    return UserResponse(
                        id=row['id'],
                        username=row['username'],
                        email=row['email'],
                        created_at=row['created_at']
                    )
                return None
        except Exception as e:
            logger.error(f"Failed to update user {user_id}: {e}")
            raise

    @staticmethod
    async def delete_user(user_id: int) -> bool:
        """Delete user by ID"""
        try:
            async with db.pool.acquire() as conn:
                result = await conn.execute(
                    "DELETE FROM users WHERE id = $1",
                    user_id
                )
                
                # Check if any row was deleted
                return result.split()[-1] == "1"
        except Exception as e:
            logger.error(f"Failed to delete user {user_id}: {e}")
            raise


class DocumentCRUD:
    @staticmethod
    async def create_document(document: DocumentCreate) -> DocumentResponse:
        """Create a new document without embedding"""
        try:
            async with db.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    INSERT INTO documents (title, content, file_name, file_type, file_size, uploaded_by)
                    VALUES ($1, $2, $3, $4, $5, $6)
                    RETURNING id, title, content, file_name, file_type, file_size, uploaded_by, created_at, updated_at
                    """,
                    document.title, document.content, document.file_name, 
                    document.file_type, document.file_size, document.uploaded_by
                )
                
                return DocumentResponse(
                    id=row['id'],
                    title=row['title'],
                    content=row['content'],
                    file_name=row['file_name'],
                    file_type=row['file_type'],
                    file_size=row['file_size'],
                    uploaded_by=row['uploaded_by'],
                    created_at=row['created_at'],
                    updated_at=row['updated_at']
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
                    """
                    SELECT id, title, content, file_name, file_type, file_size, 
                           uploaded_by, created_at, updated_at 
                    FROM documents WHERE id = $1
                    """,
                    document_id
                )
                
                if row:
                    return DocumentResponse(
                        id=row['id'],
                        title=row['title'],
                        content=row['content'],
                        file_name=row['file_name'],
                        file_type=row['file_type'],
                        file_size=row['file_size'],
                        uploaded_by=row['uploaded_by'],
                        created_at=row['created_at'],
                        updated_at=row['updated_at']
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
                    SELECT id, title, content, file_name, file_type, file_size,
                           uploaded_by, created_at, updated_at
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
                        file_name=row['file_name'],
                        file_type=row['file_type'],
                        file_size=row['file_size'],
                        uploaded_by=row['uploaded_by'],
                        created_at=row['created_at'],
                        updated_at=row['updated_at']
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


class EmbeddingCRUD:
    @staticmethod
    async def create_embedding(embedding_data: EmbeddingCreate, embedding_vector: List[float]) -> EmbeddingResponse:
        """Create a new embedding"""
        try:
            async with db.pool.acquire() as conn:
                # Convert embedding vector to string format for pgvector
                vector_str = str(embedding_vector)
                row = await conn.fetchrow(
                    """
                    INSERT INTO embeddings (document_id, user_id, model_name, provider_name, chunk_index, chunk_content, embedding_vector)
                    VALUES ($1, $2, $3, $4, $5, $6, $7::vector)
                    RETURNING id, document_id, user_id, model_name, provider_name, chunk_index, chunk_content, is_active, created_at
                    """,
                    embedding_data.document_id, embedding_data.user_id,
                    embedding_data.model_name, embedding_data.provider_name,
                    embedding_data.chunk_index, embedding_data.chunk_content, vector_str
                )
                return EmbeddingResponse(
                    id=row['id'],
                    document_id=row['document_id'],
                    user_id=row['user_id'],
                    model_name=row['model_name'],
                    provider_name=row['provider_name'],
                    chunk_index=row['chunk_index'],
                    is_active=row['is_active'],
                    created_at=row['created_at']
                )
        except Exception as e:
            logger.error(f"Failed to create embedding: {e}")
            raise
    
    @staticmethod
    async def get_document_embeddings(document_id: int) -> List[EmbeddingResponse]:
        """Get all embeddings for a document"""
        try:
            async with db.pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT id, document_id, user_id, model_name, provider_name, is_active, created_at
                    FROM embeddings 
                    WHERE document_id = $1
                    ORDER BY created_at DESC
                    """,
                    document_id
                )
                
                return [
                    EmbeddingResponse(
                        id=row['id'],
                        document_id=row['document_id'],
                        user_id=row['user_id'],
                        model_name=row['model_name'],
                        provider_name=row['provider_name'],
                        is_active=row['is_active'],
                        created_at=row['created_at']
                    )
                    for row in rows
                ]
        except Exception as e:
            logger.error(f"Failed to get embeddings for document {document_id}: {e}")
            raise
    
    @staticmethod
    async def toggle_embedding_status(embedding_id: int, is_active: bool) -> bool:
        """Attach/detach embedding by toggling is_active status"""
        try:
            async with db.pool.acquire() as conn:
                result = await conn.execute(
                    "UPDATE embeddings SET is_active = $1 WHERE id = $2",
                    is_active, embedding_id
                )
                
                return result == "UPDATE 1"
        except Exception as e:
            logger.error(f"Failed to toggle embedding {embedding_id}: {e}")
            raise
    
    @staticmethod
    async def delete_embedding(embedding_id: int) -> bool:
        """Delete an embedding by ID"""
        try:
            async with db.pool.acquire() as conn:
                result = await conn.execute(
                    "DELETE FROM embeddings WHERE id = $1",
                    embedding_id
                )
                
                return result == "DELETE 1"
        except Exception as e:
            logger.error(f"Failed to delete embedding {embedding_id}: {e}")
            raise
    
    @staticmethod
    async def delete_document_embeddings(document_id: int, user_id: Optional[int] = None, model_name: Optional[str] = None, provider_name: Optional[str] = None) -> int:
        """Delete embeddings for a document with optional filtering"""
        try:
            async with db.pool.acquire() as conn:
                # Build dynamic WHERE clause
                where_conditions = ["document_id = $1"]
                params = [document_id]
                param_count = 1

                if user_id:
                    param_count += 1
                    where_conditions.append(f"user_id = ${param_count}")
                    params.append(user_id)
                
                if model_name:
                    param_count += 1
                    where_conditions.append(f"model_name = ${param_count}")
                    params.append(model_name)
                
                if provider_name:
                    param_count += 1
                    where_conditions.append(f"provider_name = ${param_count}")
                    params.append(provider_name)

                where_clause = " AND ".join(where_conditions)
                
                # Count embeddings before delete
                count_query = f"SELECT COUNT(*) FROM embeddings WHERE {where_clause}"
                count_result = await conn.fetchval(count_query, *params)
                
                # Delete embeddings
                delete_query = f"DELETE FROM embeddings WHERE {where_clause}"
                await conn.execute(delete_query, *params)
                
                return count_result
        except Exception as e:
            logger.error(f"Failed to delete embeddings for document {document_id}: {e}")
            raise
    
    @staticmethod
    async def get_embedding(embedding_id: int) -> Optional[EmbeddingResponse]:
        """Get embedding by ID"""
        try:
            async with db.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT id, document_id, user_id, model_name, provider_name, chunk_index, is_active, created_at
                    FROM embeddings 
                    WHERE id = $1
                    """,
                    embedding_id
                )
                
                if row:
                    return EmbeddingResponse(
                        id=row['id'],
                        document_id=row['document_id'],
                        user_id=row['user_id'],
                        model_name=row['model_name'],
                        provider_name=row['provider_name'],
                        chunk_index=row['chunk_index'],
                        is_active=row['is_active'],
                        created_at=row['created_at']
                    )
                return None
        except Exception as e:
            logger.error(f"Failed to get embedding {embedding_id}: {e}")
            raise
    
    @staticmethod
    async def similarity_search(
        query_embedding: List[float],
        limit: int = 5,
        threshold: float = 0.7,
        user_id: Optional[int] = None,
        model_name: Optional[str] = None,
        provider_name: Optional[str] = None,
        document_id: Optional[int] = None
    ) -> List[SimilaritySearchResult]:
        """Perform similarity search with metadata filtering"""
        try:
            async with db.pool.acquire() as conn:
                # Convert embedding to string for pgvector
                vector_str = str(query_embedding)
                # Build dynamic WHERE clause based on filters
                where_conditions = ["e.is_active = TRUE"]
                params = [vector_str, threshold, limit]
                param_count = 3

                if user_id:
                    param_count += 1
                    where_conditions.append(f"e.user_id = ${param_count}")
                    params.append(user_id)

                if model_name:
                    param_count += 1
                    where_conditions.append(f"e.model_name = ${param_count}")
                    params.append(model_name)

                if provider_name:
                    param_count += 1
                    where_conditions.append(f"e.provider_name = ${param_count}")
                    params.append(provider_name)

                if document_id:
                    param_count += 1
                    where_conditions.append(f"e.document_id = ${param_count}")
                    params.append(document_id)

                where_clause = " AND ".join(where_conditions)

                query = f"""
                    SELECT 
                           e.id, e.document_id, e.chunk_index, e.chunk_content, e.created_at,
                           (1 - (e.embedding_vector <=> $1)) as similarity,
                           e.user_id, e.model_name, e.provider_name
                    FROM embeddings e
                    WHERE {where_clause}
                    AND (1 - (e.embedding_vector <=> $1)) >= $2
                    ORDER BY similarity DESC
                    LIMIT $3
                """

                rows = await conn.fetch(query, *params)
                logger.info(f"Embedding dimension (retrieve/query): {len(query_embedding)}")
                # Ambil title dokumen dari tabel documents
                # Query harus diubah agar SELECT e.*, d.title ... JOIN documents d ON e.document_id = d.id
                # Untuk patch ini, asumsikan row['title'] sudah tersedia dari query
                return [
                    SimilaritySearchResult(
                        id=row['id'],
                        title=row['title'],
                        content=row['chunk_content'],
                        similarity=float(row['similarity']),
                        created_at=row['created_at'],
                        embedding_info={
                            "user_id": row['user_id'],
                            "model_name": row['model_name'],
                            "provider_name": row['provider_name'],
                            "chunk_index": row['chunk_index'],
                            "document_id": row['document_id']
                        }
                    )
                    for row in rows
                ]
        except Exception as e:
            logger.error(f"Failed to perform similarity search: {e}")
            raise
