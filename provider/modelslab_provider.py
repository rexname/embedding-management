import httpx
import asyncio
import time
import os
import json
import logging
import hashlib
import struct
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception
from provider.base import EmbeddingProvider

load_dotenv()

logger = logging.getLogger(__name__)


def _is_retryable_error(exception: BaseException) -> bool:
    """Return True if the error is a retryable HTTP error."""
    if isinstance(exception, (httpx.TimeoutException, httpx.ConnectError, httpx.NetworkError)):
        logger.warning(f"Network error occurred: {exception}. Retrying...")
        return True
    if isinstance(exception, httpx.HTTPStatusError):
        # Retry on 5xx server errors, but not on 4xx client errors
        if exception.response.status_code >= 500:
            logger.warning(
                f"Server error ({exception.response.status_code}) occurred: {exception.response.text}. Retrying..."
            )
            return True
    return False # Do not retry for other errors (like 4xx)


class ModelLabProvider(EmbeddingProvider):
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or os.getenv("MODELSLAB_API_KEY")
        self.model = os.getenv("MODELSLAB_MODEL", "gpt-5-mini")
        
        # Accept either a root API URL or a full chat endpoint
        configured_base = base_url or os.getenv("MODELSLAB_BASE_URL", "https://modelslab.com/api/v7/llm")
        configured_base = configured_base.rstrip("/")
        
        # Compute endpoints robustly
        if configured_base.endswith("/chat/completions"):
            self.chat_endpoint = configured_base
            self.root_url = configured_base.rsplit("/chat/completions", 1)[0]
        else:
            self.root_url = configured_base
            self.chat_endpoint = f"{configured_base}/chat/completions"
        
        # Some ModelLab v7 endpoints require the API key in the request payload as 'key'
        self._use_key_in_payload = ("/api/v7/" in self.root_url) or ("/api/v7/" in self.chat_endpoint)
        
        if not self.api_key:
            logger.warning("No ModelLab API key provided")
            raise ValueError("MODELSLAB_API_KEY environment variable is required")
        
        # Set up headers based on endpoint type
        headers = {"Content-Type": "application/json"}
        
        if self._use_key_in_payload:
            # ModelLab v7 API uses key in header AND payload
            headers["key"] = self.api_key
        else:
            # Standard OpenAI-compatible endpoints use Bearer auth
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        self.client = httpx.AsyncClient(
            headers=headers,
            timeout=httpx.Timeout(60.0, connect=10.0),
            limits=httpx.Limits(
                max_keepalive_connections=50, 
                max_connections=200,
                keepalive_expiry=30.0
            ),
            # Remove http2=True to avoid dependency issues
        )
        
        logger.info(f"ModelLab provider initialized with model: {self.model}")
        logger.info(f"ModelLab endpoint: {self.chat_endpoint}")
    
    async def get_embedding(self, text: str) -> List[float]:
        """Get embedding vector for given text using ModelLab chat model
        
        This method wraps the internal retry-enabled logic with final
        error handling to ensure a fallback is always provided.
        """
        try:
            return await self._get_embedding_internal(text)
        except Exception as e:
            # This will catch exceptions after all retries have failed,
            # or non-retryable exceptions on the first attempt.
            if not isinstance(e, (httpx.HTTPStatusError, httpx.RequestError)):
                logger.error(f"An unexpected application error occurred in ModelLab provider: {e}", exc_info=True)
            
            # The retryable errors are already logged by _is_retryable_error.
            # Log a final "giving up" message for clarity.
            logger.error(f"Giving up on ModelLab for this request after retries, due to: {e}")
            
            # Fallback to hash-based embedding
            return self._generate_hash_embedding(text)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_fixed(2),
        retry=retry_if_exception(_is_retryable_error)
    )
    async def _get_embedding_internal(self, text: str) -> List[float]:
        """Get embedding vector for given text using ModelLab chat model (internal, with retry)
        
        Uses text analysis approach to generate consistent semantic representation.
        Allows exceptions to bubble up to be handled by the tenacity decorator.
        """
        # Strict JSON output prompt
        system_prompt = (
            "Kamu mesin ekstraksi fitur. Kembalikan JSON valid sesuai schema:\n"
            '{\"sentiment\": float, \"formality\": float, \"complexity\": float, \"certainty\": float, \"action\": float}\n'
            "Nilai tiap fitur di range [-1, 1]. Jangan ada teks lain."
        )
        user_prompt = f'{{\"text\": {json.dumps(text[:1000])} }}'
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        # Prepare payload
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0,
            "top_p": 0,
            "max_tokens": 80,
            "stop": ["\n\n", "```"],
        }
        if self._use_key_in_payload:
            payload["key"] = self.api_key
            payload["model_id"] = self.model
            del payload["model"]
        logger.debug(f"Generating strict JSON semantic features for: {text[:50]}...")
        response = await self.client.post(
            self.chat_endpoint,
            json=payload
        )
        response.raise_for_status()
        result = response.json()
        # Try to extract content
        content = None
        if 'choices' in result and len(result['choices']) > 0:
            content = result['choices'][0]['message']['content'].strip()
        elif 'response' in result:
            content = result['response'].strip()
        elif 'message' in result:
            content = result['message'].strip()
        elif isinstance(result, dict) and 'content' in result:
            content = result['content'].strip()
        else:
            logger.debug(f"Unknown response format: {list(result.keys())}")
            if isinstance(result, str):
                content = result.strip()
            else:
                # This is a non-retryable parsing error, raise it to be caught by the outer handler
                raise ValueError(f"Cannot parse ModelLab response: {result}")
        if content:
            try:
                # Clean up any markdown
                content = content.replace('```json', '').replace('```', '').strip()
                # Parse JSON
                features_dict = json.loads(content)
                # Validate schema
                required_keys = ["sentiment", "formality", "complexity", "certainty", "action"]
                if not all(k in features_dict for k in required_keys):
                    raise ValueError(f"Missing keys in ModelLab response: {features_dict}")
                features = [max(-1.0, min(1.0, float(features_dict[k]))) for k in required_keys]
                embedding = self._expand_simple_features_to_embedding(features, text)
                logger.debug(f"Generated embedding from strict JSON features: {features}")
                logger.info(f"Embedding dimension (generate): {len(embedding)}")
                return embedding
            except Exception as e:
                logger.error(f"Failed to parse JSON semantic features: {e}")
                logger.debug(f"Raw content: {content[:200]}...")
                # Re-raise the parsing error so it's not retried but handled by the outer function
                raise e
        else:
            # This is also a non-retryable error
            raise ValueError(f"No content found in ModelLab response. Keys: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
    
    def _expand_simple_features_to_embedding(self, features: List[float], text: str) -> List[float]:
        """Expand 5 semantic features to 1536-dimensional embedding using mathematical functions"""
        
        # Use text hash as seed for reproducibility
        text_hash = hashlib.sha256(text.encode()).hexdigest()
        seed = int(text_hash[:8], 16) % 1000000
        
        # Extract the 5 core features
        sentiment, formality, complexity, certainty, action = features[:5]
        
        embedding = []
        
        # Method 1: Basic polynomial expansions (300 dimensions)
        for i in range(300):
            f1 = features[i % 5]
            f2 = features[(i + 1) % 5]
            
            # Polynomial with text-specific variation
            hash_influence = ((seed + i) % 1000) / 1000.0 - 0.5
            value = f1 * f2 + f1 * hash_influence * 0.3 + f2 * 0.1
            embedding.append(max(-1.0, min(1.0, value)))
        
        # Method 2: Trigonometric transformations (300 dimensions)
        import math
        for i in range(300):
            f = features[i % 5]
            phase = (seed + i) * 0.01
            
            # Sine/cosine transformations
            if i % 2 == 0:
                value = f * math.sin(f * math.pi + phase) * 0.8
            else:
                value = f * math.cos(f * 2 * math.pi + phase) * 0.8
            embedding.append(max(-1.0, min(1.0, value)))
        
        # Method 3: Feature interactions with text properties (300 dimensions)
        text_length_factor = min(1.0, len(text) / 1000.0)  # Text length influence
        word_count_factor = min(1.0, len(text.split()) / 100.0)  # Word count influence
        
        for i in range(300):
            f1_idx = i % 5
            f2_idx = (i + 2) % 5
            f1, f2 = features[f1_idx], features[f2_idx]
            
            # Complex interaction with text properties
            text_factor = text_length_factor if i % 2 == 0 else word_count_factor
            hash_mod = ((seed + i) % 100) / 100.0
            
            value = (f1 + f2) * text_factor * 0.5 + (f1 - f2) * hash_mod * 0.3
            embedding.append(max(-1.0, min(1.0, value)))
        
        # Method 4: Recursive feature building (300 dimensions)
        evolving_features = features[:]
        for i in range(300):
            prev_val = evolving_features[i % len(evolving_features)]
            base_feature = features[i % 5]
            
            # Evolve features based on previous values
            evolution_factor = ((seed + i) % 50) / 50.0
            new_val = prev_val * 0.6 + base_feature * 0.4 + evolution_factor * 0.1
            new_val = max(-1.0, min(1.0, new_val))
            
            embedding.append(new_val)
            evolving_features.append(new_val)
            
            # Keep evolving_features manageable
            if len(evolving_features) > 20:
                evolving_features = evolving_features[-10:]
        
        # Method 5: Character-based variations (300 dimensions)
        char_features = []
        for char in text[:20]:  # Use first 20 characters
            char_val = (ord(char) % 256) / 256.0 * 2 - 1  # Map to [-1, 1]
            char_features.append(char_val)
        
        # Pad or truncate to 20
        while len(char_features) < 20:
            char_features.append(0.0)
        char_features = char_features[:20]
        
        for i in range(300):
            semantic_feature = features[i % 5]
            char_feature = char_features[i % 20]
            
            # Combine semantic and character-level features
            combined = semantic_feature * 0.7 + char_feature * 0.3
            embedding.append(max(-1.0, min(1.0, combined)))
        
        # Method 6: Fill remaining dimensions (36 dimensions)
        for i in range(36):
            # Simple weighted combinations
            weights = [0.3, 0.25, 0.2, 0.15, 0.1]
            value = sum(features[j] * weights[j] for j in range(5))
            
            # Add some variation
            variation = ((seed + i) % 200) / 200.0 - 0.5
            value += variation * 0.1
            
            embedding.append(max(-1.0, min(1.0, value)))
        
        # Ensure exactly 1536 dimensions
        embedding = embedding[:1536]
        while len(embedding) < 1536:
            embedding.append(0.0)
        
        # Final normalization - make it unit vector like real embeddings
        import math
        magnitude = math.sqrt(sum(x * x for x in embedding))
        if magnitude > 0:
            embedding = [x / magnitude for x in embedding]
        
        return embedding
    
    def _expand_features_to_embedding(self, features: List[float], text: str) -> List[float]:
        """Expand 20 semantic features to 1536-dimensional embedding using mathematical functions"""
        
        # Use text hash as seed for reproducibility
        text_hash = hashlib.sha256(text.encode()).hexdigest()
        seed = int(text_hash[:8], 16) % 1000000
        
        embedding = []
        
        # Method 1: Polynomial combinations (300 dimensions)
        for i in range(300):
            f1 = features[i % 20]
            f2 = features[(i + 1) % 20]
            f3 = features[(i + 2) % 20]
            
            # Polynomial combination with hash influence
            hash_influence = (seed + i) / 1000000.0 - 0.5
            value = (f1 * f2 + f2 * f3 * 0.5 + f1 * f3 * 0.3) + hash_influence * 0.1
            embedding.append(max(-1.0, min(1.0, value)))
        
        # Method 2: Trigonometric transformations (400 dimensions)
        import math
        for i in range(400):
            f = features[i % 20]
            phase = (seed + i) * 0.01
            
            # Trigonometric transformation
            value = f * math.sin(f * math.pi + phase) * 0.7
            embedding.append(max(-1.0, min(1.0, value)))
        
        # Method 3: Cross-feature interactions (400 dimensions)
        for i in range(400):
            f1_idx = i % 20
            f2_idx = (i + 7) % 20  # Prime offset for good distribution
            f3_idx = (i + 13) % 20
            
            f1, f2, f3 = features[f1_idx], features[f2_idx], features[f3_idx]
            
            # Complex interaction
            hash_mod = ((seed + i) % 1000) / 1000.0
            value = (f1 + f2) * f3 * 0.5 + (f1 - f2) * hash_mod * 0.3
            embedding.append(max(-1.0, min(1.0, value)))
        
        # Method 4: Recursive feature building (400 dimensions)
        base_features = features[:]
        for i in range(400):
            prev_val = base_features[i % len(base_features)]
            curr_feature = features[i % 20]
            
            # Recursive update
            new_val = prev_val * 0.7 + curr_feature * 0.3 + (seed % (i + 1)) / 1000000.0
            new_val = max(-1.0, min(1.0, new_val))
            
            embedding.append(new_val)
            base_features.append(new_val)
        
        # Method 5: Fill remaining with weighted averages (36 dimensions)
        for i in range(36):
            # Weighted average of random feature combinations
            indices = [(seed + i * 7) % 20, (seed + i * 11) % 20, (seed + i * 13) % 20]
            weights = [0.5, 0.3, 0.2]
            
            value = sum(features[idx] * w for idx, w in zip(indices, weights))
            embedding.append(max(-1.0, min(1.0, value)))
        
        # Ensure exactly 1536 dimensions
        embedding = embedding[:1536]
        while len(embedding) < 1536:
            embedding.append(0.0)
        
        # Final normalization - make it unit vector like real embeddings
        import math
        magnitude = math.sqrt(sum(x * x for x in embedding))
        if magnitude > 0:
            embedding = [x / magnitude for x in embedding]
        
        return embedding
    
    def _generate_hash_embedding(self, text: str) -> List[float]:
        """Generate hash-based embedding as ultimate fallback"""
        logger.info("Using hash-based embedding fallback")
        
        # Create multiple hashes for better distribution
        hash1 = hashlib.sha256(text.encode()).digest()
        hash2 = hashlib.sha256((text + "_salt1").encode()).digest()
        hash3 = hashlib.sha256((text + "_salt2").encode()).digest()
        hash4 = hashlib.md5(text.encode()).digest()
        
        embedding = []
        
        # Convert hashes to floats
        all_bytes = hash1 + hash2 + hash3 + hash4
        
        for i in range(0, min(len(all_bytes), 1536 * 4), 4):
            if len(embedding) >= 1536:
                break
            chunk = all_bytes[i:i+4]
            if len(chunk) == 4:
                # Convert 4 bytes to float and normalize
                value = struct.unpack('>I', chunk)[0]
                normalized = (value / (2**32 - 1)) * 2 - 1  # Map to [-1, 1]
                embedding.append(normalized)
        
        # Pad to 1536 dimensions if needed
        while len(embedding) < 1536:
            embedding.append(0.0)
        
        return embedding[:1536]
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()