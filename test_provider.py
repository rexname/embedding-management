#!/usr/bin/env python3
import asyncio
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def test_provider():
    """Test the embedding provider"""
    try:
        from provider import get_embedding_provider
        
        print("🔧 Testing embedding provider...")
        provider = get_embedding_provider()
        print(f"✅ Using provider: {type(provider).__name__}")
        
        # Test embedding generation
        text = "This is a test sentence"
        embedding = await provider.get_embedding(text)
        print(f"✅ Generated embedding with {len(embedding)} dimensions")
        
        return True
    except Exception as e:
        print(f"❌ Provider test failed: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_provider())
    if success:
        print("🎉 All tests passed!")
    else:
        print("💥 Tests failed!")
        sys.exit(1)
