"""
Mock embedding provider for testing
"""

from typing import List
import random
import asyncio


class MockEmbeddingProvider:
    """Mock embedding provider that generates random embeddings for testing"""
    
    def __init__(self, dimension: int = 1536):
        self.dimension = dimension
    
    async def get_embedding(self, text: str) -> List[float]:
        """Generate a mock embedding vector"""
        # Simulate API delay
        await asyncio.sleep(0.1)
        
        # Generate deterministic random embedding based on text hash
        random.seed(hash(text) % (2**32))
        embedding = [random.uniform(-1, 1) for _ in range(self.dimension)]
        
        # Normalize the vector (optional, for more realistic behavior)
        norm = sum(x**2 for x in embedding) ** 0.5
        if norm > 0:
            embedding = [x / norm for x in embedding]
        logger.info(f"Embedding dimension (generate): {len(embedding)}")
        return embedding
