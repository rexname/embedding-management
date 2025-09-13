from abc import ABC, abstractmethod
from typing import List


class EmbeddingProvider(ABC):
    """
    Abstract base class for embedding providers.
    All embedding providers should inherit from this class and implement the required methods.
    """

    @abstractmethod
    async def get_embedding(self, text: str) -> List[float]:
        """
        Get the embedding for a given text.

        :param text: The text to get the embedding for.
        :return: The embedding for the text.
        """
        raise NotImplementedError

    async def close(self):
        """
        Close the provider and release any resources.
        The default implementation does nothing.
        """
        pass