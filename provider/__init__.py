import os
import logging
from typing import Union, TYPE_CHECKING
from .mock_provider import MockEmbeddingProvider

if TYPE_CHECKING:
    from .openai_provider import OpenAIProvider
    from .ollama_provider import OllamaProvider

logger = logging.getLogger(__name__)


def get_embedding_provider() -> Union["OpenAIProvider", "OllamaProvider", MockEmbeddingProvider]:
    """Factory function to get the appropriate embedding provider"""
    provider_type = os.getenv('EMBEDDING_PROVIDER', 'mock').lower()
    
    if provider_type == 'openai':
        try:
            from .openai_provider import OpenAIProvider
            return OpenAIProvider()
        except Exception as e:
            logger.warning(f"Failed to initialize OpenAI provider: {e}. Falling back to mock provider.")
            return MockEmbeddingProvider()
    elif provider_type == 'ollama':
        try:
            from .ollama_provider import OllamaProvider
            return OllamaProvider()
        except Exception as e:
            logger.warning(f"Failed to initialize Ollama provider: {e}. Falling back to mock provider.")
            return MockEmbeddingProvider()
    elif provider_type == 'mock':
        return MockEmbeddingProvider()
    else:
        logger.warning(f"Unsupported embedding provider: {provider_type}. Using mock provider.")
        return MockEmbeddingProvider()
