#!/usr/bin/env python3
"""
Installation script for Smart RAG API
Handles PyMuPDF installation issues on Windows
"""

import subprocess
import sys
import os
from pathlib import Path

def install_pymupdf_alternative():
    """Try alternative methods to install PyMuPDF"""
    print("🔧 Attempting to install PyMuPDF with alternative methods...")
    
    # Method 1: Try installing from wheel
    try:
        print("📦 Method 1: Installing from pre-compiled wheel...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", 
            "PyMuPDF", "--only-binary=PyMuPDF"
        ])
        print("✅ PyMuPDF installed successfully from wheel!")
        return True
    except subprocess.CalledProcessError:
        print("❌ Wheel installation failed")
    
    # Method 2: Try installing with specific version
    try:
        print("📦 Method 2: Installing specific PyMuPDF version...")
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", 
            "PyMuPDF==1.23.7", "--only-binary=PyMuPDF"
        ])
        print("✅ PyMuPDF installed successfully!")
        return True
    except subprocess.CalledProcessError:
        print("❌ Specific version installation failed")
    
    # Method 3: Try installing without PyMuPDF (use alternative)
    print("⚠️  PyMuPDF installation failed. Installing alternative PDF library...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", 
            "pdfplumber", "pdf2image"
        ])
        print("✅ Installed alternative PDF libraries (pdfplumber, pdf2image)")
        return True
    except subprocess.CalledProcessError:
        print("❌ Alternative PDF libraries installation failed")
        return False

def install_requirements():
    """Install requirements with special handling for PyMuPDF"""
    print("🚀 Installing Smart RAG API dependencies...")
    
    # First, install basic requirements without PyMuPDF
    basic_requirements = [
        "fastapi==0.104.1",
        "uvicorn==0.24.0", 
        "python-multipart==0.0.6",
        "pydantic==2.5.0",
        "chromadb==0.4.18",
        "sentence-transformers==2.2.2",
        "python-docx==1.1.0",
        "pandas==2.1.4",
        "pytesseract==0.3.10",
        "Pillow==10.1.0",
        "google-generativeai==0.3.2",
        "langchain==0.1.0",
        "langchain-google-genai==0.0.6",
        "python-dotenv==1.0.0",
        "aiofiles==23.2.1",
        "easyocr==1.7.0",
        "numpy==1.24.3",
        "streamlit==1.29.0",
        "requests==2.31.0"
    ]
    
    print("📦 Installing basic requirements...")
    for req in basic_requirements:
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", req
            ])
            print(f"✅ Installed {req}")
        except subprocess.CalledProcessError:
            print(f"❌ Failed to install {req}")
    
    # Try to install PyMuPDF
    print("\n📦 Installing PyMuPDF...")
    if not install_pymupdf_alternative():
        print("⚠️  PyMuPDF installation failed. You may need to:")
        print("   1. Install Microsoft Visual Studio Build Tools")
        print("   2. Or use the alternative PDF processing mode")
        print("   3. Or run: pip install PyMuPDF --only-binary=PyMuPDF")

def create_alternative_document_processor():
    """Create an alternative document processor that doesn't rely on PyMuPDF"""
    print("🔧 Creating alternative document processor...")
    
    alternative_code = '''import os
import base64
import io
import re
from typing import List, Dict, Any
from pathlib import Path
import asyncio

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    print("⚠️  PyMuPDF not available, using alternative PDF processing")

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False

from docx import Document
import pandas as pd
import sqlite3
import pytesseract
from PIL import Image
import easyocr
import numpy as np

class DocumentProcessor:
    def __init__(self):
        self.chunk_size = 1000
        self.chunk_overlap = 200
        self.ocr_reader = easyocr.Reader(['en'])
        
    async def process_document(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Process different document types and return text chunks
        """
        file_extension = file_path.suffix.lower()
        
        try:
            if file_extension == '.pdf':
                return await self._process_pdf(file_path)
            elif file_extension == '.docx':
                return await self._process_docx(file_path)
            elif file_extension == '.txt':
                return await self._process_txt(file_path)
            elif file_extension in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']:
                return await self._process_image(file_path)
            elif file_extension == '.csv':
                return await self._process_csv(file_path)
            elif file_extension == '.db':
                return await self._process_sqlite(file_path)
            else:
                raise ValueError(f"Unsupported file type: {file_extension}")
                
        except Exception as e:
            raise Exception(f"Error processing document {file_path}: {str(e)}")
    
    async def _process_pdf(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Process PDF files using available libraries
        """
        chunks = []
        
        if PYMUPDF_AVAILABLE:
            # Use PyMuPDF if available
            doc = fitz.open(file_path)
            
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                text = page.get_text()
                
                # Extract images and perform OCR if needed
                image_list = page.get_images()
                for img_index, img in enumerate(image_list):
                    xref = img[0]
                    pix = fitz.Pixmap(doc, xref)
                    if pix.n - pix.alpha < 4:  # GRAY or RGB
                        img_data = pix.tobytes("png")
                        img_pil = Image.open(io.BytesIO(img_data))
                        ocr_text = pytesseract.image_to_string(img_pil)
                        if ocr_text.strip():
                            text += f"\\n[Image {img_index + 1}]: {ocr_text.strip()}"
                    pix = None
                
                cleaned_text = self._clean_text(text)
                page_chunks = self._create_chunks(cleaned_text, page_num + 1)
                chunks.extend(page_chunks)
            
            doc.close()
            
        elif PDFPLUMBER_AVAILABLE:
            # Use pdfplumber as alternative
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    text = page.extract_text() or ""
                    cleaned_text = self._clean_text(text)
                    page_chunks = self._create_chunks(cleaned_text, page_num + 1)
                    chunks.extend(page_chunks)
        else:
            raise Exception("No PDF processing library available. Please install PyMuPDF or pdfplumber.")
        
        return chunks
    
    async def _process_docx(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Process DOCX files using python-docx
        """
        doc = Document(file_path)
        text = ""
        
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\\n"
        
        # Process tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join([cell.text for cell in row.cells])
                text += row_text + "\\n"
        
        cleaned_text = self._clean_text(text)
        return self._create_chunks(cleaned_text)
    
    async def _process_txt(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Process plain text files
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        cleaned_text = self._clean_text(text)
        return self._create_chunks(cleaned_text)
    
    async def _process_image(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Process image files using OCR
        """
        image = Image.open(file_path)
        
        # Use EasyOCR for better accuracy
        results = self.ocr_reader.readtext(np.array(image))
        text = " ".join([result[1] for result in results])
        
        # Fallback to pytesseract if EasyOCR fails
        if not text.strip():
            text = pytesseract.image_to_string(image)
        
        cleaned_text = self._clean_text(text)
        return self._create_chunks(cleaned_text)
    
    async def _process_csv(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Process CSV files using pandas
        """
        df = pd.read_csv(file_path)
        
        # Convert DataFrame to text representation
        text = df.to_string(index=False)
        
        # Add column descriptions
        text += f"\\n\\nColumns: {', '.join(df.columns.tolist())}"
        text += f"\\nRows: {len(df)}"
        text += f"\\nData types: {dict(df.dtypes)}"
        
        cleaned_text = self._clean_text(text)
        return self._create_chunks(cleaned_text)
    
    async def _process_sqlite(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Process SQLite database files
        """
        conn = sqlite3.connect(file_path)
        cursor = conn.cursor()
        
        # Get table names
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        text = f"Database: {file_path.name}\\n"
        text += f"Tables: {', '.join([table[0] for table in tables])}\\n\\n"
        
        for table in tables:
            table_name = table[0]
            text += f"Table: {table_name}\\n"
            
            # Get table schema
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()
            text += f"Columns: {', '.join([col[1] for col in columns])}\\n"
            
            # Get sample data
            cursor.execute(f"SELECT * FROM {table_name} LIMIT 10")
            rows = cursor.fetchall()
            if rows:
                text += "Sample data:\\n"
                for row in rows:
                    text += str(row) + "\\n"
            text += "\\n"
        
        conn.close()
        
        cleaned_text = self._clean_text(text)
        return self._create_chunks(cleaned_text)
    
    async def process_image_base64(self, image_base64: str) -> str:
        """
        Process base64 encoded image for OCR
        """
        try:
            # Decode base64 image
            image_data = base64.b64decode(image_base64)
            image = Image.open(io.BytesIO(image_data))
            
            # Use EasyOCR for better accuracy
            results = self.ocr_reader.readtext(np.array(image))
            text = " ".join([result[1] for result in results])
            
            # Fallback to pytesseract if EasyOCR fails
            if not text.strip():
                text = pytesseract.image_to_string(image)
            
            return self._clean_text(text)
            
        except Exception as e:
            raise Exception(f"Error processing base64 image: {str(e)}")
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize text
        """
        # Remove extra whitespace
        text = re.sub(r'\\s+', ' ', text)
        
        # Remove special characters but keep punctuation
        text = re.sub(r'[^\\w\\s\\.\\,\\!\\?\\;\\:\\-\\(\\)\\[\\]\\{\\}]', '', text)
        
        # Normalize line breaks
        text = text.replace('\\n', ' ').replace('\\r', ' ')
        
        return text.strip()
    
    def _create_chunks(self, text: str, page: int = None) -> List[Dict[str, Any]]:
        """
        Create overlapping text chunks
        """
        chunks = []
        words = text.split()
        
        for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
            chunk_words = words[i:i + self.chunk_size]
            chunk_text = " ".join(chunk_words)
            
            if chunk_text.strip():
                chunk_data = {
                    "content": chunk_text,
                    "metadata": {
                        "chunk_index": len(chunks),
                        "page": page,
                        "word_count": len(chunk_words)
                    }
                }
                chunks.append(chunk_data)
        
        return chunks
'''
    
    with open('document_processor_alternative.py', 'w') as f:
        f.write(alternative_code)
    
    print("✅ Created alternative document processor")

def main():
    """Main installation function"""
    print("🤖 Smart RAG API - Installation Script")
    print("=" * 50)
    
    # Install requirements
    install_requirements()
    
    # Create alternative document processor
    create_alternative_document_processor()
    
    print("\n" + "=" * 50)
    print("✅ Installation completed!")
    print("\n📝 Next steps:")
    print("1. Set up your Google API key in .env file")
    print("2. Run: python start.py")
    print("3. Or run: python main.py to start the API server")

if __name__ == "__main__":
    main() 