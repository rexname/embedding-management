from openai import AsyncOpenAI
import os
from typing import List
import logging

logger = logging.getLogger(__name__)


class OpenAIProvider:
    def __init__(self):
        self.api_key = os.getenv('OPENAI_API_KEY')
        if not self.api_key or self.api_key == "sk-your-actual-openai-api-key-here":
            logger.warning("No valid OpenAI API key provided")
            raise ValueError("OPENAI_API_KEY environment variable is required and must be a valid API key")
        
        # Initialize the async OpenAI client
        base_url = os.getenv("OPENAI_API_BASE") or os.getenv("OPENAI_BASE_URL")
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=base_url
        )
        logger.info("OpenAI provider initialized")
    
    async def get_embedding(self, text: str) -> List[float]:
        """Get embedding vector for given text using OpenAI API"""
        try:
            response = await self.client.embeddings.create(
                model="text-embedding-ada-002",
                input=text
            )
            embedding = response.data[0].embedding
            logger.debug(f"Generated embedding for text: {text[:50]}...")
            return embedding
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise
