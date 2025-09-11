import aiohttp
import os
from typing import List
import logging

logger = logging.getLogger(__name__)


class OllamaProvider:
    def __init__(self, base_url: str = None):
        self.base_url = base_url or os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
        self.model = os.getenv('OLLAMA_MODEL', 'nomic-embed-text')
        logger.info(f"Ollama provider initialized with URL: {self.base_url}")
    
    async def get_embedding(self, text: str) -> List[float]:
        """Get embedding vector for given text using Ollama API"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/api/embeddings",
                    json={"model": self.model, "prompt": text}
                ) as response:
                    if response.status != 200:
                        raise Exception(f"Ollama API error: {response.status}")
                    
                    data = await response.json()
                    embedding = data['embedding']
                    logger.debug(f"Generated embedding for text: {text[:50]}...")
                    return embedding
        except Exception as e:
            logger.error(f"Failed to generate embedding with Ollama: {e}")
            raise
