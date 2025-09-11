-- Initialize database for REST Embedding API
-- This script will be executed when the PostgreSQL container starts

-- Create the pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create documents table
CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    embedding vector(1536),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create index for similarity search using cosine distance
CREATE INDEX IF NOT EXISTS documents_embedding_cosine_idx 
ON documents USING ivfflat (embedding vector_cosine_ops) 
WITH (lists = 100);

-- Create index for similarity search using L2 distance (alternative)
CREATE INDEX IF NOT EXISTS documents_embedding_l2_idx 
ON documents USING ivfflat (embedding vector_l2_ops) 
WITH (lists = 100);

-- Create index for text search
CREATE INDEX IF NOT EXISTS documents_title_idx ON documents(title);
CREATE INDEX IF NOT EXISTS documents_created_at_idx ON documents(created_at DESC);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger to automatically update updated_at
CREATE TRIGGER update_documents_updated_at 
    BEFORE UPDATE ON documents 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Insert sample data (optional)
INSERT INTO documents (title, content) VALUES 
('Sample Document 1', 'This is a sample document about artificial intelligence and machine learning.'),
('Sample Document 2', 'This document discusses natural language processing and text embeddings.'),
('Sample Document 3', 'A guide to building REST APIs with FastAPI and PostgreSQL.')
ON CONFLICT DO NOTHING;
