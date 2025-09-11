#!/usr/bin/env python3
"""
Quick start script for REST Embedding API
"""

import os
import sys
import subprocess
import time

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e.stderr}")
        return False

def check_prerequisites():
    """Check if required tools are installed"""
    print("🔍 Checking prerequisites...")
    
    # Check Python
    if not run_command("python3 --version", "Checking Python"):
        print("Please install Python 3.11 or higher")
        return False
    
    # Check Docker
    if not run_command("docker --version", "Checking Docker"):
        print("Please install Docker")
        return False
    
    # Check Docker Compose
    if not run_command("docker-compose --version", "Checking Docker Compose"):
        print("Please install Docker Compose")
        return False
    
    return True

def setup_environment():
    """Setup environment variables"""
    if not os.path.exists('.env'):
        print("📝 Creating .env file...")
        if os.path.exists('.env.example'):
            run_command("cp .env.example .env", "Copying environment file")
            print("⚠️  Please edit .env file with your API keys before running")
        else:
            print("❌ .env.example not found")
            return False
    else:
        print("✅ .env file already exists")
    
    return True

def start_services():
    """Start the services"""
    print("🚀 Starting services with Docker Compose...")
    
    # Start database first
    if not run_command("docker-compose up -d postgres", "Starting PostgreSQL"):
        return False
    
    print("⏳ Waiting for database to be ready...")
    time.sleep(10)
    
    # Build and start API
    if not run_command("docker-compose up --build -d api", "Building and starting API"):
        return False
    
    print("⏳ Waiting for API to be ready...")
    time.sleep(5)
    
    return True

def test_api():
    """Test if API is responding"""
    print("🧪 Testing API health...")
    
    max_retries = 30
    for i in range(max_retries):
        try:
            import requests
            response = requests.get("http://localhost:8000/health", timeout=5)
            if response.status_code == 200:
                print("✅ API is healthy and responding")
                return True
        except:
            pass
        
        print(f"⏳ Waiting for API... ({i+1}/{max_retries})")
        time.sleep(2)
    
    print("❌ API is not responding")
    return False

def show_urls():
    """Show useful URLs"""
    print("\n🌟 REST Embedding API is ready!")
    print("📋 Useful URLs:")
    print("   API Base:         http://localhost:8000")
    print("   API Docs:         http://localhost:8000/docs")
    print("   ReDoc:            http://localhost:8000/redoc")
    print("   Health Check:     http://localhost:8000/health")
    print("   Detailed Health:  http://localhost:8000/health/detailed")
    print("\n📚 Try creating a document:")
    print('   curl -X POST "http://localhost:8000/documents/" \\')
    print('        -H "Content-Type: application/json" \\')
    print('        -d \'{"title": "Test Doc", "content": "This is a test document"}\'')

def main():
    """Main function"""
    print("🚀 REST Embedding API Quick Start")
    print("=" * 50)
    
    if not check_prerequisites():
        sys.exit(1)
    
    if not setup_environment():
        sys.exit(1)
    
    if not start_services():
        print("❌ Failed to start services")
        print("📋 Check logs with: docker-compose logs")
        sys.exit(1)
    
    if test_api():
        show_urls()
    else:
        print("❌ API failed to start properly")
        print("📋 Check logs with: docker-compose logs api")
        sys.exit(1)

if __name__ == "__main__":
    main()
