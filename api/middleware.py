"""
X-API-Key authentication middleware
"""

from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
import logging

from config import settings

logger = logging.getLogger(__name__)


class APIKeyMiddleware(BaseHTTPMiddleware):
    """Middleware untuk validasi X-API-Key header"""
    
    def __init__(self, app, excluded_paths=None):
        super().__init__(app)
        # Endpoints yang dikecualikan dari validasi API key
        self.excluded_paths = excluded_paths or [
            "/health",
            "/health/detailed",
            "/docs",
            "/redoc",
            "/openapi.json"
        ]
    
    async def dispatch(self, request: Request, call_next):
        """Proses setiap request untuk validasi API key"""
        
        # Skip validasi untuk endpoints yang dikecualikan
        if any(request.url.path.startswith(path) for path in self.excluded_paths):
            return await call_next(request)
        
        # Ambil X-API-Key dari header
        api_key = request.headers.get("X-API-Key")
        
        if not api_key:
            return JSONResponse(
                status_code=401,
                content={
                    "error": "Unauthorized",
                    "detail": "X-API-Key header is required",
                    "timestamp": "2025-09-14T10:00:00Z"
                }
            )
        
        if api_key != settings.api_key:
            logger.warning(f"Invalid API key attempt from {request.client.host}")
            return JSONResponse(
                status_code=403,
                content={
                    "error": "Forbidden", 
                    "detail": "Invalid API key",
                    "timestamp": "2025-09-14T10:00:00Z"
                }
            )
        
        # API key valid, lanjutkan ke endpoint
        response = await call_next(request)
        return response
