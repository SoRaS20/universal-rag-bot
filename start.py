#!/usr/bin/env python3
"""
Startup script for the Smart RAG API
"""

import os
import sys
import subprocess
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed"""
    required_packages = [
        'fastapi',
        'uvicorn',
        'chromadb',
        'sentence_transformers',
        'google.generativeai',
        'streamlit'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("❌ Missing required packages:")
        for package in missing_packages:
            print(f"   - {package}")
        print("\nPlease install missing packages with:")
        print("pip install -r requirements.txt")
        return False
    
    return True

def check_environment():
    """Check if environment is properly configured"""
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key or api_key == "your_google_api_key_here":
        print("⚠️  Warning: GOOGLE_API_KEY not set or using default value")
        print("Please set your Google API key in the .env file")
        print("Get your API key from: https://makersuite.google.com/app/apikey")
        return False
    
    return True

def create_directories():
    """Create necessary directories"""
    directories = ['uploads', 'chroma_db', 'test_files']
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
    print("✅ Created necessary directories")

def start_api_server():
    """Start the FastAPI server"""
    print("🚀 Starting Smart RAG API Server...")
    print("📖 API Documentation will be available at: http://localhost:8000/docs")
    print("🌐 API will be available at: http://localhost:8000")
    print("=" * 50)
    
    try:
        import uvicorn
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"❌ Error starting server: {e}")

def start_streamlit():
    """Start the Streamlit frontend"""
    print("🚀 Starting Streamlit Frontend...")
    print("🌐 Web interface will be available at: http://localhost:8501")
    print("=" * 50)
    
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "streamlit_app.py",
            "--server.port=8501",
            "--server.address=0.0.0.0"
        ])
    except KeyboardInterrupt:
        print("\n👋 Streamlit stopped by user")
    except Exception as e:
        print(f"❌ Error starting Streamlit: {e}")

def main():
    """Main startup function"""
    print("🤖 Smart RAG API - Startup Script")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Check environment
    if not check_environment():
        print("\n⚠️  Continuing without API key (some features may not work)")
    
    # Create directories
    create_directories()
    
    # Ask user what to start
    print("\nWhat would you like to start?")
    print("1. API Server only")
    print("2. Streamlit Frontend only")
    print("3. Both (API + Frontend)")
    print("4. Run tests")
    
    choice = input("\nEnter your choice (1-4): ").strip()
    
    if choice == "1":
        start_api_server()
    elif choice == "2":
        start_streamlit()
    elif choice == "3":
        print("Starting both services...")
        print("API will be at http://localhost:8000")
        print("Frontend will be at http://localhost:8501")
        
        # Start API in background
        import threading
        api_thread = threading.Thread(target=start_api_server, daemon=True)
        api_thread.start()
        
        # Start Streamlit
        start_streamlit()
    elif choice == "4":
        print("🧪 Running test suite...")
        subprocess.run([sys.executable, "test_api.py"])
    else:
        print("❌ Invalid choice. Please run the script again.")

if __name__ == "__main__":
    main() 