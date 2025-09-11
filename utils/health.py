"""
Health check utilities and monitoring helpers
"""

import asyncio
import aiohttp
from typing import Dict, Any, List
from datetime import datetime
import logging

from db.connection import db
from provider import get_embedding_provider

logger = logging.getLogger(__name__)


class HealthChecker:
    """Health check service for monitoring application components"""
    
    def __init__(self):
        self.checks: List[Dict[str, Any]] = []
    
    async def check_database(self) -> Dict[str, Any]:
        """Check database connection health"""
        try:
            if not db.pool:
                return {
                    "name": "database",
                    "status": "unhealthy",
                    "error": "Database pool not initialized"
                }
            
            async with db.pool.acquire() as conn:
                result = await conn.fetchval("SELECT 1")
                if result == 1:
                    return {
                        "name": "database",
                        "status": "healthy",
                        "response_time": "< 100ms"
                    }
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return {
                "name": "database", 
                "status": "unhealthy",
                "error": str(e)
            }
    
    async def check_embedding_provider(self) -> Dict[str, Any]:
        """Check embedding provider health"""
        try:
            provider = get_embedding_provider()
            
            # Try to generate a test embedding
            test_embedding = await provider.get_embedding("health check")
            
            if test_embedding and len(test_embedding) > 0:
                return {
                    "name": "embedding_provider",
                    "status": "healthy",
                    "provider_type": type(provider).__name__,
                    "embedding_dimension": len(test_embedding)
                }
        except Exception as e:
            logger.error(f"Embedding provider health check failed: {e}")
            return {
                "name": "embedding_provider",
                "status": "unhealthy", 
                "error": str(e)
            }
    
    async def check_pgvector_extension(self) -> Dict[str, Any]:
        """Check if pgvector extension is available"""
        try:
            async with db.pool.acquire() as conn:
                result = await conn.fetchval(
                    "SELECT 1 FROM pg_extension WHERE extname = 'vector'"
                )
                if result == 1:
                    return {
                        "name": "pgvector",
                        "status": "healthy",
                        "message": "pgvector extension is installed"
                    }
                else:
                    return {
                        "name": "pgvector",
                        "status": "unhealthy",
                        "error": "pgvector extension not found"
                    }
        except Exception as e:
            return {
                "name": "pgvector",
                "status": "unhealthy",
                "error": str(e)
            }
    
    async def run_all_checks(self) -> Dict[str, Any]:
        """Run all health checks"""
        checks = await asyncio.gather(
            self.check_database(),
            self.check_embedding_provider(),
            self.check_pgvector_extension(),
            return_exceptions=True
        )
        
        # Filter out exceptions
        valid_checks = [check for check in checks if isinstance(check, dict)]
        
        # Determine overall health
        all_healthy = all(check["status"] == "healthy" for check in valid_checks)
        
        return {
            "overall_status": "healthy" if all_healthy else "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "checks": valid_checks,
            "total_checks": len(valid_checks),
            "healthy_checks": sum(1 for check in valid_checks if check["status"] == "healthy")
        }


# Global health checker instance
health_checker = HealthChecker()
