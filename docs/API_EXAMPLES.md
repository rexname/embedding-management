# API Examples & Documentation

Kumpulan contoh penggunaan REST Embedding API dengan curl commands dan Python requests.

## Authentication

API ini tidak memerlukan authentication untuk saat ini. Semua endpoints dapat diakses langsung.

## Base URL

- Development: `http://localhost:8000`
- Production: `https://your-domain.com`

## 1. Health Check

### Basic Health Check
```bash
curl "http://localhost:8000/health"
```

**Response:**
```json
{
    "status": "healthy",
    "message": "Service is running",
    "timestamp": "2025-09-11T10:00:00.000Z"
}
```

### Detailed Health Check
```bash
curl "http://localhost:8000/health/detailed"
```

## 2. User Management

### Create User
```bash
curl -X POST "http://localhost:8000/users/" \
  -F "username=researcher_1" \
  -F "email=researcher@university.edu"
```

**Response:**
```json
{
    "message": "User created successfully",
    "user": {
        "id": 1,
        "username": "researcher_1",
        "email": "researcher@university.edu",
        "created_at": "2025-09-11T10:00:00.000Z"
    }
}
```

### Get User by ID
```bash
curl "http://localhost:8000/users/1"
```

## 3. Document Management

### Create Document (JSON Content)
```bash
curl -X POST "http://localhost:8000/documents/" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Machine Learning in Healthcare",
    "content": "Machine learning has revolutionized healthcare by enabling predictive analytics, diagnostic assistance, and personalized treatment plans. This document explores various applications of ML in medical settings, including image recognition for radiology, natural language processing for clinical notes, and predictive models for patient outcomes.",
    "uploaded_by": 1
  }'
```

### Upload Text File
```bash
# Buat file test dulu
echo "This is a research paper about artificial intelligence and neural networks. The paper discusses deep learning architectures, training methodologies, and applications in computer vision and natural language processing." > research_paper.txt

# Upload file
curl -X POST "http://localhost:8000/documents/upload/" \
  -F "file=@research_paper.txt" \
  -F "title=AI Research Paper" \
  -F "user_id=1"
```

### Upload PDF File
```bash
curl -X POST "http://localhost:8000/documents/upload/" \
  -F "file=@document.pdf" \
  -F "title=Research Document" \
  -F "user_id=1"
```

### Get Document by ID
```bash
curl "http://localhost:8000/documents/1"
```

### List All Documents (Paginated)
```bash
# Default: skip=0, limit=100
curl "http://localhost:8000/documents/"

# With pagination
curl "http://localhost:8000/documents/?skip=0&limit=10"
```

### Delete Document
```bash
curl -X DELETE "http://localhost:8000/documents/1"
```

## 4. Embedding Management

### Get Document Embeddings
```bash
curl "http://localhost:8000/documents/1/embeddings/"
```

**Response:**
```json
{
    "document_id": 1,
    "embeddings": [
        {
            "id": 1,
            "user_id": 1,
            "model_name": "openai",
            "provider_name": "openai",
            "is_active": true,
            "created_at": "2025-09-11T10:00:00.000Z"
        }
    ]
}
```

### Create Additional Embedding
```bash
curl -X POST "http://localhost:8000/documents/1/embeddings/" \
  -F "user_id=1" \
  -F "model_name=text-embedding-3-small" \
  -F "provider_name=openai"
```

## 5. Similarity Search

### Basic Search
```bash
curl -X POST "http://localhost:8000/search/similarity/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "machine learning artificial intelligence",
    "limit": 5,
    "threshold": 0.7
  }'
```

### Search with Filters
```bash
curl -X POST "http://localhost:8000/search/similarity/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "neural networks deep learning",
    "limit": 10,
    "threshold": 0.6,
    "user_id": 1,
    "model_name": "openai",
    "provider_name": "openai"
  }'
```

**Response:**
```json
{
    "results": [
        {
            "id": 1,
            "title": "AI Research Paper",
            "content": "This is a research paper about artificial intelligence...",
            "similarity": 0.95,
            "created_at": "2025-09-11T10:00:00.000Z",
            "embedding_info": {
                "user_id": 1,
                "model_name": "openai",
                "provider_name": "openai"
            }
        }
    ],
    "total": 1,
    "search_metadata": {
        "query": "neural networks deep learning",
        "limit": 10,
        "threshold": 0.6,
        "filters_applied": {
            "user_id": 1,
            "model_name": "openai"
        }
    }
}
```

## Python Examples

### Setup
```python
import requests
import json

BASE_URL = "http://localhost:8000"
```

### Create User
```python
def create_user(username, email):
    response = requests.post(
        f"{BASE_URL}/users/",
        data={
            "username": username,
            "email": email
        }
    )
    return response.json()

# Usage
user = create_user("data_scientist", "ds@company.com")
user_id = user["user"]["id"]
print(f"Created user with ID: {user_id}")
```

### Upload Document
```python
def upload_document(title, content, user_id):
    response = requests.post(
        f"{BASE_URL}/documents/",
        json={
            "title": title,
            "content": content,
            "uploaded_by": user_id
        }
    )
    return response.json()

# Usage
doc = upload_document(
    title="NLP Research",
    content="Natural language processing involves computational techniques for analyzing and understanding human language...",
    user_id=user_id
)
doc_id = doc["id"]
print(f"Created document with ID: {doc_id}")
```

### Upload File
```python
def upload_file(file_path, title, user_id):
    with open(file_path, 'rb') as f:
        files = {'file': f}
        data = {
            'title': title,
            'user_id': user_id
        }
        response = requests.post(
            f"{BASE_URL}/documents/upload/",
            files=files,
            data=data
        )
    return response.json()

# Usage
result = upload_file("research.txt", "Research Paper", user_id)
print(f"Uploaded file, document ID: {result['document_id']}")
```

### Search Documents
```python
def search_documents(query, limit=5, threshold=0.7, **filters):
    search_data = {
        "query": query,
        "limit": limit,
        "threshold": threshold,
        **filters
    }
    
    response = requests.post(
        f"{BASE_URL}/search/similarity/",
        json=search_data
    )
    return response.json()

# Usage
results = search_documents(
    query="machine learning algorithms",
    limit=10,
    threshold=0.6,
    user_id=user_id
)

print(f"Found {results['total']} results:")
for result in results['results']:
    print(f"- {result['title']} (similarity: {result['similarity']:.2f})")
```

### Get Document Embeddings
```python
def get_document_embeddings(doc_id):
    response = requests.get(f"{BASE_URL}/documents/{doc_id}/embeddings/")
    return response.json()

# Usage
embeddings = get_document_embeddings(doc_id)
print(f"Document has {len(embeddings['embeddings'])} embeddings")
```

## Complete Workflow Example

```python
import requests

BASE_URL = "http://localhost:8000"

# 1. Create user
user_response = requests.post(f"{BASE_URL}/users/", data={
    "username": "researcher",
    "email": "researcher@example.com"
})
user_id = user_response.json()["user"]["id"]

# 2. Upload documents
docs = [
    {
        "title": "ML in Healthcare",
        "content": "Machine learning applications in healthcare include diagnostic imaging, drug discovery, and personalized treatment plans..."
    },
    {
        "title": "NLP Techniques", 
        "content": "Natural language processing techniques such as tokenization, named entity recognition, and sentiment analysis..."
    },
    {
        "title": "Computer Vision",
        "content": "Computer vision algorithms for object detection, image classification, and facial recognition systems..."
    }
]

doc_ids = []
for doc in docs:
    response = requests.post(f"{BASE_URL}/documents/", json={
        **doc,
        "uploaded_by": user_id
    })
    doc_ids.append(response.json()["id"])

# 3. Search for similar documents
search_response = requests.post(f"{BASE_URL}/search/similarity/", json={
    "query": "medical AI machine learning healthcare",
    "limit": 5,
    "threshold": 0.5
})

results = search_response.json()
print(f"Found {results['total']} relevant documents:")
for result in results['results']:
    print(f"- {result['title']} (similarity: {result['similarity']:.2f})")
```

## Error Handling

### Common Error Responses

#### 404 - Not Found
```json
{
    "detail": "Document not found"
}
```

#### 400 - Bad Request
```json
{
    "detail": "File type text/html not supported. Allowed: ['text/plain', 'application/pdf', ...]"
}
```

#### 500 - Internal Server Error
```json
{
    "error": "Internal Server Error",
    "detail": "Database connection failed",
    "timestamp": "2025-09-11T10:00:00.000Z"
}
```

### Python Error Handling
```python
try:
    response = requests.post(f"{BASE_URL}/documents/", json=doc_data)
    response.raise_for_status()  # Raises HTTPError for bad responses
    result = response.json()
except requests.exceptions.HTTPError as e:
    print(f"HTTP Error: {e}")
    print(f"Response: {response.text}")
except requests.exceptions.RequestException as e:
    print(f"Request Error: {e}")
```

## Performance Tips

1. **Batch Operations**: Upload multiple documents sekaligus jika memungkinkan
2. **Pagination**: Gunakan pagination untuk list documents dengan dataset besar
3. **Search Optimization**: Set threshold yang reasonable (0.6-0.8) untuk balance relevance vs speed
4. **Filtering**: Gunakan filters (user_id, model_name) untuk mempercepat search pada dataset besar
5. **Connection Pooling**: Gunakan session untuk multiple requests:

```python
import requests

with requests.Session() as session:
    # Multiple requests menggunakan session yang sama
    user = session.post(f"{BASE_URL}/users/", data=user_data)
    doc = session.post(f"{BASE_URL}/documents/", json=doc_data)
    results = session.post(f"{BASE_URL}/search/similarity/", json=search_data)
```
