#!/usr/bin/env python3
"""
Example script to test REST Embedding API
"""

import requests
import json
import time

# Configuration
BASE_URL = "http://localhost:8000"
TIMEOUT = 10

def test_health():
    """Test health endpoints"""
    print("🔍 Testing health endpoints...")
    
    try:
        # Basic health check
        response = requests.get(f"{BASE_URL}/health", timeout=TIMEOUT)
        print(f"Health check: {response.status_code} - {response.json()}")
        
        # Detailed health check
        response = requests.get(f"{BASE_URL}/health/detailed", timeout=TIMEOUT)
        print(f"Detailed health: {response.status_code}")
        if response.status_code == 200:
            health_data = response.json()
            print(f"Overall status: {health_data.get('overall_status')}")
            print(f"Healthy checks: {health_data.get('healthy_checks')}/{health_data.get('total_checks')}")
        
        return True
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

def test_document_operations():
    """Test document CRUD operations"""
    print("\n📝 Testing document operations...")
    
    try:
        # Create a document
        doc_data = {
            "title": "Test Document",
            "content": "This is a test document about artificial intelligence and machine learning. It contains information about neural networks, deep learning, and natural language processing."
        }
        
        print("Creating document...")
        response = requests.post(f"{BASE_URL}/documents/", json=doc_data, timeout=TIMEOUT)
        if response.status_code != 200:
            print(f"❌ Failed to create document: {response.status_code} - {response.text}")
            return False
        
        document = response.json()
        doc_id = document['id']
        print(f"✅ Created document with ID: {doc_id}")
        
        # Get the document
        print(f"Retrieving document {doc_id}...")
        response = requests.get(f"{BASE_URL}/documents/{doc_id}", timeout=TIMEOUT)
        if response.status_code == 200:
            print("✅ Document retrieved successfully")
        else:
            print(f"❌ Failed to retrieve document: {response.status_code}")
        
        # List documents
        print("Listing documents...")
        response = requests.get(f"{BASE_URL}/documents/?limit=5", timeout=TIMEOUT)
        if response.status_code == 200:
            documents = response.json()
            print(f"✅ Found {len(documents)} documents")
        else:
            print(f"❌ Failed to list documents: {response.status_code}")
        
        return doc_id
        
    except Exception as e:
        print(f"❌ Document operations failed: {e}")
        return None

def test_similarity_search(doc_id=None):
    """Test similarity search"""
    print("\n🔍 Testing similarity search...")
    
    try:
        # Search for similar documents
        search_data = {
            "query": "artificial intelligence neural networks",
            "limit": 5,
            "threshold": 0.1  # Low threshold to get results
        }
        
        print("Searching for similar documents...")
        response = requests.post(f"{BASE_URL}/search/similarity/", json=search_data, timeout=TIMEOUT)
        if response.status_code != 200:
            print(f"❌ Failed to search: {response.status_code} - {response.text}")
            return False
        
        results = response.json()
        print(f"✅ Found {results['total']} similar documents")
        
        for i, result in enumerate(results['results'][:3]):
            print(f"  {i+1}. {result['title']} (similarity: {result['similarity']:.3f})")
        
        return True
        
    except Exception as e:
        print(f"❌ Similarity search failed: {e}")
        return False

def cleanup_test_data(doc_id):
    """Clean up test documents"""
    if not doc_id:
        return
    
    print(f"\n🧹 Cleaning up test data...")
    try:
        response = requests.delete(f"{BASE_URL}/documents/{doc_id}", timeout=TIMEOUT)
        if response.status_code == 200:
            print("✅ Test document deleted")
        else:
            print(f"⚠️  Failed to delete test document: {response.status_code}")
    except Exception as e:
        print(f"⚠️  Cleanup failed: {e}")

def main():
    """Main test function"""
    print("🧪 REST Embedding API Test Suite")
    print("=" * 50)
    
    # Test health
    if not test_health():
        print("❌ API is not healthy, stopping tests")
        return
    
    # Wait a bit for everything to be ready
    print("\n⏳ Waiting for services to be fully ready...")
    time.sleep(2)
    
    # Test document operations
    doc_id = test_document_operations()
    
    # Test similarity search
    if doc_id:
        time.sleep(1)  # Wait for embedding to be processed
        test_similarity_search(doc_id)
    
    # Cleanup
    cleanup_test_data(doc_id)
    
    print("\n✅ Test suite completed!")
    print("\n📋 Manual Testing URLs:")
    print(f"   API Docs: {BASE_URL}/docs")
    print(f"   Health:   {BASE_URL}/health")

if __name__ == "__main__":
    main()
