import os
import base64
import io
import re
from typing import List, Dict, Any
from pathlib import Path
import asyncio

import fitz  # PyMuPDF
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
        Process PDF files using PyMuPDF
        """
        chunks = []
        doc = fitz.open(file_path)
        
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            
            # Extract text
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
                        text += f"\n[Image {img_index + 1}]: {ocr_text.strip()}"
                pix = None
            
            # Clean and chunk text
            cleaned_text = self._clean_text(text)
            page_chunks = self._create_chunks(cleaned_text, page_num + 1)
            chunks.extend(page_chunks)
        
        doc.close()
        return chunks
    
    async def _process_docx(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Process DOCX files using python-docx
        """
        doc = Document(file_path)
        text = ""
        
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        
        # Process tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join([cell.text for cell in row.cells])
                text += row_text + "\n"
        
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
        text += f"\n\nColumns: {', '.join(df.columns.tolist())}"
        text += f"\nRows: {len(df)}"
        text += f"\nData types: {dict(df.dtypes)}"
        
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
        
        text = f"Database: {file_path.name}\n"
        text += f"Tables: {', '.join([table[0] for table in tables])}\n\n"
        
        for table in tables:
            table_name = table[0]
            text += f"Table: {table_name}\n"
            
            # Get table schema
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()
            text += f"Columns: {', '.join([col[1] for col in columns])}\n"
            
            # Get sample data
            cursor.execute(f"SELECT * FROM {table_name} LIMIT 10")
            rows = cursor.fetchall()
            if rows:
                text += "Sample data:\n"
                for row in rows:
                    text += str(row) + "\n"
            text += "\n"
        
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
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep punctuation
        text = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)\[\]\{\}]', '', text)
        
        # Normalize line breaks
        text = text.replace('\n', ' ').replace('\r', ' ')
        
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