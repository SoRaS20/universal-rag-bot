#!/usr/bin/env python3
"""
Test script for the Smart RAG API
"""

import requests
import json
import base64
import os
from pathlib import Path

# API configuration
API_BASE_URL = "http://localhost:8000"

def test_api_health():
    """Test if the API is running"""
    try:
        response = requests.get(f"{API_BASE_URL}/")
        if response.status_code == 200:
            print("✅ API is running")
            return True
        else:
            print("❌ API is not responding correctly")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to API: {e}")
        return False

def test_file_upload(file_path: Path):
    """Test file upload functionality"""
    try:
        with open(file_path, 'rb') as f:
            files = {'file': (file_path.name, f, 'application/octet-stream')}
            response = requests.post(f"{API_BASE_URL}/upload", files=files)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ File uploaded successfully: {file_path.name}")
            print(f"   File ID: {result['file_id']}")
            print(f"   Chunks processed: {result['chunks_processed']}")
            return result['file_id']
        else:
            print(f"❌ Upload failed: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Upload error: {e}")
        return None

def test_query(question: str, file_id: str = None, image_path: Path = None):
    """Test query functionality"""
    try:
        request_data = {"question": question}
        
        if file_id:
            request_data["file_id"] = file_id
        
        if image_path and image_path.exists():
            with open(image_path, 'rb') as f:
                image_data = f.read()
                image_base64 = base64.b64encode(image_data).decode('utf-8')
                request_data["image_base64"] = image_base64
        
        response = requests.post(f"{API_BASE_URL}/query", json=request_data)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Query successful")
            print(f"   Answer: {result['answer'][:100]}...")
            print(f"   Confidence: {result['confidence']:.2%}")
            print(f"   Sources: {len(result['sources'])} found")
            return result
        else:
            print(f"❌ Query failed: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Query error: {e}")
        return None

def test_list_files():
    """Test file listing functionality"""
    try:
        response = requests.get(f"{API_BASE_URL}/files")
        if response.status_code == 200:
            files = response.json()["files"]
            print(f"✅ Found {len(files)} uploaded files")
            for file in files:
                print(f"   - {file['filename']} (ID: {file['file_id'][:8]}...)")
            return files
        else:
            print(f"❌ Failed to list files: {response.text}")
            return []
    except Exception as e:
        print(f"❌ List files error: {e}")
        return []

def create_test_files():
    """Create sample test files"""
    test_dir = Path("test_files")
    test_dir.mkdir(exist_ok=True)
    
    # Create sample text file
    text_file = test_dir / "sample.txt"
    with open(text_file, 'w') as f:
        f.write("""
        This is a sample text document for testing the RAG API.
        
        Key Information:
        - Project: Smart RAG API
        - Technology: Python, FastAPI, ChromaDB
        - Features: Multi-format document processing
        - LLM: Google Gemini
        
        The system can process various document types including:
        - PDF files with text and images
        - Word documents (.docx)
        - Plain text files
        - Images with OCR capabilities
        - CSV data files
        - SQLite databases
        
        This test document contains information about the project
        and can be used to verify the question-answering capabilities.
        """)
    
    # Create sample CSV file
    csv_file = test_dir / "sample.csv"
    with open(csv_file, 'w') as f:
        f.write("""Name,Age,Department,Salary
John Doe,30,Engineering,75000
Jane Smith,28,Marketing,65000
Bob Johnson,35,Sales,70000
Alice Brown,32,HR,60000
Charlie Wilson,29,Engineering,72000""")
    
    print("✅ Created test files in test_files/ directory")
    return test_dir

def run_comprehensive_test():
    """Run a comprehensive test of the API"""
    print("🚀 Starting Smart RAG API Test Suite")
    print("=" * 50)
    
    # Test 1: API Health
    if not test_api_health():
        print("❌ API is not available. Please start the server first.")
        return
    
    print("\n" + "=" * 50)
    
    # Test 2: Create test files
    test_dir = create_test_files()
    
    # Test 3: Upload test files
    uploaded_files = []
    
    # Upload text file
    text_file = test_dir / "sample.txt"
    if text_file.exists():
        file_id = test_file_upload(text_file)
        if file_id:
            uploaded_files.append(("text", file_id))
    
    # Upload CSV file
    csv_file = test_dir / "sample.csv"
    if csv_file.exists():
        file_id = test_file_upload(csv_file)
        if file_id:
            uploaded_files.append(("csv", file_id))
    
    print("\n" + "=" * 50)
    
    # Test 4: Query tests
    if uploaded_files:
        print("🧪 Running Query Tests")
        
        # Test 1: General question
        print("\n--- Test 1: General Question ---")
        test_query("What is this document about?", uploaded_files[0][1])
        
        # Test 2: Specific question
        print("\n--- Test 2: Specific Question ---")
        test_query("What technologies are mentioned?", uploaded_files[0][1])
        
        # Test 3: CSV data question
        if len(uploaded_files) > 1:
            print("\n--- Test 3: CSV Data Question ---")
            test_query("What is the average salary?", uploaded_files[1][1])
        
        # Test 4: Cross-document question
        print("\n--- Test 4: Cross-Document Question ---")
        test_query("What are the main features of the system?")
    
    print("\n" + "=" * 50)
    
    # Test 5: List files
    print("📋 File Management Test")
    test_list_files()
    
    print("\n" + "=" * 50)
    print("✅ Test suite completed!")

if __name__ == "__main__":
    run_comprehensive_test() 