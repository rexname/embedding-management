import os
import logging
from typing import Union, TYPE_CHECKING
from .mock_provider import MockEmbeddingProvider

if TYPE_CHECKING:
    from .modelslab_provider import ModelLabProvider

logger = logging.getLogger(__name__)


def get_embedding_provider() -> Union["ModelLabProvider", MockEmbeddingProvider]:
    """Factory function to get the appropriate embedding provider"""
    provider_type = os.getenv('EMBEDDING_PROVIDER', 'modelslab').lower()
    
    if provider_type == 'modelslab':
        try:
            from .modelslab_provider import ModelLabProvider
            return ModelLabProvider()
        except Exception as e:
            logger.warning(f"Failed to initialize ModelLab provider: {e}. Falling back to mock provider.")
            return MockEmbeddingProvider()
    elif provider_type == 'mock':
        return MockEmbeddingProvider()
    else:
        logger.warning(f"Unsupported embedding provider: {provider_type}. Only 'modelslab' and 'mock' are supported. Using mock provider.")
        return MockEmbeddingProvider()
