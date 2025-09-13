import os
import logging
from typing import Union, TYPE_CHECKING

if TYPE_CHECKING:
    from .modelslab_provider import ModelLabProvider

logger = logging.getLogger(__name__)


def get_embedding_provider() -> "ModelLabProvider":
    """Factory function to get the appropriate embedding provider"""
    provider_type = os.getenv('EMBEDDING_PROVIDER', 'modelslab').lower()
    
    if provider_type == 'modelslab':
        try:
            from .modelslab_provider import ModelLabProvider
            return ModelLabProvider()
        except Exception as e:
            logger.error(f"Failed to initialize ModelLab provider: {e}.")
            raise e
    else:
        logger.error(f"Unsupported embedding provider: {provider_type}. Only 'modelslab' is supported.")
        raise ValueError(f"Unsupported embedding provider: {provider_type}")