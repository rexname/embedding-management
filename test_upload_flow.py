#!/usr/bin/env python3
"""
Test script untuk flow upload dokumen sampai jadi vector
"""

import asyncio
import aiohttp
import json
from io import BytesIO

BASE_URL = "http://localhost:8000"

async def test_upload_flow():
    """Test complete upload flow"""
    
    async with aiohttp.ClientSession() as session:
        
        # 1. Create user first
        print("🔥 Step 1: Creating user...")
        user_data = aiohttp.FormData()
        user_data.add_field('username', 'test_user')
        user_data.add_field('email', 'test@example.com')
        
        async with session.post(f"{BASE_URL}/users/", data=user_data) as resp:
            if resp.status == 200:
                user_result = await resp.json()
                user_id = user_result['user']['id']
                print(f"✅ User created with ID: {user_id}")
            else:
                print(f"❌ Failed to create user: {resp.status}")
                text = await resp.text()
                print(f"Response: {text}")
                return

        # 2. Test text upload via JSON
        print("\n🔥 Step 2: Uploading document via JSON...")
        document_data = {
            "title": "Test Document",
            "content": "This is a test document about machine learning and artificial intelligence.",
            "uploaded_by": user_id
        }
        
        async with session.post(f"{BASE_URL}/documents/", json=document_data) as resp:
            if resp.status == 200:
                doc_result = await resp.json()
                doc_id = doc_result['id']
                print(f"✅ Document created with ID: {doc_id}")
            else:
                print(f"❌ Failed to create document: {resp.status}")
                text = await resp.text()
                print(f"Response: {text}")
                return

        # 3. Test file upload
        print("\n🔥 Step 3: Uploading file...")
        
        # Create a test file
        test_content = """This is a test file for uploading.
        It contains information about natural language processing, 
        document embeddings, and vector similarity search.
        
        FastAPI is a modern, fast (high-performance), web framework 
        for building APIs with Python 3.6+ based on standard Python 
        type hints.
        """
        
        file_data = aiohttp.FormData()
        file_data.add_field('file', 
                           BytesIO(test_content.encode('utf-8')), 
                           filename='test_document.txt',
                           content_type='text/plain')
        file_data.add_field('title', 'Uploaded Test File')
        file_data.add_field('user_id', str(user_id))
        
        async with session.post(f"{BASE_URL}/documents/upload/", data=file_data) as resp:
            if resp.status == 200:
                upload_result = await resp.json()
                upload_doc_id = upload_result['document_id']
                print(f"✅ File uploaded with document ID: {upload_doc_id}")
                print(f"📁 File info: {upload_result['file_info']}")
            else:
                print(f"❌ Failed to upload file: {resp.status}")
                text = await resp.text()
                print(f"Response: {text}")
                return

        # 4. Check embeddings for first document
        print(f"\n🔥 Step 4: Checking embeddings for document {doc_id}...")
        async with session.get(f"{BASE_URL}/documents/{doc_id}/embeddings/") as resp:
            if resp.status == 200:
                embeddings_result = await resp.json()
                embeddings = embeddings_result['embeddings']
                print(f"✅ Found {len(embeddings)} embeddings")
                for emb in embeddings:
                    print(f"   - ID: {emb['id']}, Model: {emb['model_name']}, Provider: {emb['provider_name']}")
            else:
                print(f"❌ Failed to get embeddings: {resp.status}")

        # 5. Check embeddings for uploaded file
        print(f"\n🔥 Step 5: Checking embeddings for uploaded document {upload_doc_id}...")
        async with session.get(f"{BASE_URL}/documents/{upload_doc_id}/embeddings/") as resp:
            if resp.status == 200:
                embeddings_result = await resp.json()
                embeddings = embeddings_result['embeddings']
                print(f"✅ Found {len(embeddings)} embeddings")
                for emb in embeddings:
                    print(f"   - ID: {emb['id']}, Model: {emb['model_name']}, Provider: {emb['provider_name']}")
            else:
                print(f"❌ Failed to get embeddings: {resp.status}")

        # 6. Test similarity search
        print(f"\n🔥 Step 6: Testing similarity search...")
        search_data = {
            "query": "artificial intelligence machine learning",
            "limit": 5,
            "threshold": 0.1
        }
        
        async with session.post(f"{BASE_URL}/search/similarity/", json=search_data) as resp:
            if resp.status == 200:
                search_result = await resp.json()
                results = search_result.get('results', [])
                print(f"✅ Found {len(results)} similar documents")
                for i, result in enumerate(results, 1):
                    print(f"   {i}. Title: {result['title']}")
                    print(f"      Similarity: {result.get('similarity', 'N/A')}")
                    print(f"      Content preview: {result['content'][:100]}...")
            else:
                print(f"❌ Failed to search: {resp.status}")
                text = await resp.text()
                print(f"Response: {text}")

        # 7. List all documents
        print(f"\n🔥 Step 7: Listing all documents...")
        async with session.get(f"{BASE_URL}/documents/") as resp:
            if resp.status == 200:
                docs = await resp.json()
                print(f"✅ Found {len(docs)} documents total")
                for doc in docs:
                    print(f"   - ID: {doc['id']}, Title: {doc['title']}")
                    print(f"     Uploaded by: {doc.get('uploaded_by', 'Unknown')}")
            else:
                print(f"❌ Failed to list documents: {resp.status}")

        print(f"\n🎉 Upload flow test completed!")

if __name__ == "__main__":
    print("🚀 Starting upload flow test...")
    print("Make sure the API is running on http://localhost:8000")
    asyncio.run(test_upload_flow())
