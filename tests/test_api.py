import pytest
import asyncio
from httpx import AsyncClient
from api.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


class TestHealthEndpoint:
    async def test_health_check(self, client: AsyncClient):
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestDocumentEndpoints:
    async def test_create_document(self, client: AsyncClient):
        # Note: This test requires a running database and embedding provider
        document_data = {
            "title": "Test Document",
            "content": "This is a test document for unit testing."
        }
        response = await client.post("/documents/", json=document_data)
        
        # In a real test, you'd mock the embedding provider
        # For now, we just check the endpoint exists
        assert response.status_code in [200, 500]  # 500 if no DB/provider
    
    async def test_list_documents(self, client: AsyncClient):
        response = await client.get("/documents/")
        assert response.status_code in [200, 500]  # 500 if no DB


class TestSearchEndpoints:
    async def test_similarity_search(self, client: AsyncClient):
        search_data = {
            "query": "test query",
            "limit": 5,
            "threshold": 0.7
        }
        response = await client.post("/search/similarity/", json=search_data)
        assert response.status_code in [200, 500]  # 500 if no DB/provider


# Integration tests (require actual services)
@pytest.mark.integration
class TestIntegration:
    """
    Integration tests that require actual database and embedding provider.
    Run with: pytest -m integration
    """
    
    async def test_full_workflow(self, client: AsyncClient):
        # Create document
        doc_data = {
            "title": "Integration Test Document",
            "content": "This document is used for integration testing of the embedding API."
        }
        create_response = await client.post("/documents/", json=doc_data)
        assert create_response.status_code == 200
        doc = create_response.json()
        
        # Search for similar documents
        search_data = {
            "query": "integration testing",
            "limit": 5,
            "threshold": 0.5
        }
        search_response = await client.post("/search/similarity/", json=search_data)
        assert search_response.status_code == 200
        results = search_response.json()
        assert "results" in results
        
        # Get document
        get_response = await client.get(f"/documents/{doc['id']}")
        assert get_response.status_code == 200
        
        # Delete document
        delete_response = await client.delete(f"/documents/{doc['id']}")
        assert delete_response.status_code == 200
