import os
import base64
import io
import uuid
from typing import Optional, List, Dict, Any
from pathlib import Path
import asyncio

import uvicorn
from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import google.generativeai as genai
from dotenv import load_dotenv

from document_processor import DocumentProcessor
from vector_store import VectorStore
from llm_service import LLMService

# Load environment variables
load_dotenv()

# Configure Google Generative AI
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

app = FastAPI(
    title="Smart RAG API",
    description="A Retrieval-Augmented Generation API for document-based question answering",
    version="1.0.0"
)

# Initialize services
document_processor = DocumentProcessor()
vector_store = VectorStore()
llm_service = LLMService()

# Store uploaded files metadata
uploaded_files = {}

class QueryRequest(BaseModel):
    question: str
    image_base64: Optional[str] = None
    file_id: Optional[str] = None

class QueryResponse(BaseModel):
    answer: str
    context: str
    sources: List[Dict[str, Any]]
    confidence: float

class UploadResponse(BaseModel):
    file_id: str
    filename: str
    file_type: str
    chunks_processed: int
    message: str

@app.get("/")
async def root():
    return {"message": "Smart RAG API is running! Use /docs for API documentation"}

@app.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload and process a document for RAG operations
    """
    try:
        # Generate unique file ID
        file_id = str(uuid.uuid4())
        
        # Create uploads directory if it doesn't exist
        upload_dir = Path("uploads")
        upload_dir.mkdir(exist_ok=True)
        
        # Save uploaded file
        file_path = upload_dir / f"{file_id}_{file.filename}"
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Process document
        chunks = await document_processor.process_document(file_path)
        
        # Store embeddings in vector store
        await vector_store.add_documents(chunks, file_id, file.filename)
        
        # Store metadata
        uploaded_files[file_id] = {
            "filename": file.filename,
            "file_type": file.content_type,
            "chunks_processed": len(chunks),
            "file_path": str(file_path)
        }
        
        return UploadResponse(
            file_id=file_id,
            filename=file.filename,
            file_type=file.content_type,
            chunks_processed=len(chunks),
            message="Document processed successfully"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")

# @app.post("/query", response_model=QueryResponse)
# async def query_documents(request: QueryRequest):
#     """
#     Query documents using text and/or image
#     """
#     try:
#         # Process image if provided
#         image_text = ""
#         if request.image_base64:
#             image_text = await document_processor.process_image_base64(request.image_base64)
#             # Combine image text with question for better context
#             enhanced_question = f"{request.question} [Image content: {image_text}]"
#         else:
#             enhanced_question = request.question
        
#         # Perform vector search
#         if request.file_id:
#             # Search in specific file
#             if request.file_id not in uploaded_files:
#                 raise HTTPException(status_code=404, detail="File ID not found")
#             results = await vector_store.search(enhanced_question, file_id=request.file_id)
#         else:
#             # Search across all documents
#             results = await vector_store.search(enhanced_question)
        
#         if not results:
#             return QueryResponse(
#                 answer="I couldn't find relevant information to answer your question.",
#                 context="",
#                 sources=[],
#                 confidence=0.0
#             )
        
#         # Construct context from search results
#         context = "\n\n".join([result["content"] for result in results])
#         sources = [
#             {
#                 "filename": result["metadata"]["filename"],
#                 "chunk_index": result["metadata"]["chunk_index"],
#                 "page": result["metadata"].get("page", "N/A"),
#                 "similarity_score": result["similarity_score"]
#             }
#             for result in results
#         ]
        
#         # Generate answer using LLM
#         answer = await llm_service.generate_answer(enhanced_question, context)
        
#         # Calculate confidence based on similarity scores
#         avg_confidence = sum(result["similarity_score"] for result in results) / len(results)
        
#         return QueryResponse(
#             answer=answer,
#             context=context[:500] + "..." if len(context) > 500 else context,
#             sources=sources,
#             confidence=avg_confidence
#         )
        
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

@app.post("/query", response_model=QueryResponse)
async def query_documents(
    question: str = Form(..., description="Your question about the documents"),
    image_base64: Optional[str] = Form(None, description="Optional base64 encoded image"),
    file_id: Optional[str] = Form(None, description="Optional specific file ID to query")
):
    """
    Query documents using text and/or image
    """
    try:
        # Process image if provided
        image_text = ""
        if image_base64:
            image_text = await document_processor.process_image_base64(image_base64)
            # Combine image text with question for better context
            enhanced_question = f"{question} [Image content: {image_text}]"
        else:
            enhanced_question = question
        
        # Perform vector search
        if file_id:
            # Search in specific file
            if file_id not in uploaded_files:
                raise HTTPException(status_code=404, detail="File ID not found")
            results = await vector_store.search(enhanced_question, file_id=file_id)
        else:
            # Search across all documents
            results = await vector_store.search(enhanced_question)
        
        if not results:
            return QueryResponse(
                answer="I couldn't find relevant information to answer your question.",
                context="",
                sources=[],
                confidence=0.0
            )
        
        # Construct context from search results
        context = "\n\n".join([result["content"] for result in results])
        sources = [
            {
                "filename": result["metadata"]["filename"],
                "chunk_index": result["metadata"]["chunk_index"],
                "page": result["metadata"].get("page", "N/A"),
                "similarity_score": result["similarity_score"]
            }
            for result in results
        ]
        
        # Generate answer using LLM
        answer = await llm_service.generate_answer(enhanced_question, context)
        
        # Calculate confidence based on similarity scores
        avg_confidence = sum(result["similarity_score"] for result in results) / len(results)
        
        return QueryResponse(
            answer=answer,
            context=context[:500] + "..." if len(context) > 500 else context,
            sources=sources,
            confidence=avg_confidence
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

@app.get("/files")
async def list_uploaded_files():
    """
    List all uploaded files
    """
    return {
        "files": [
            {
                "file_id": file_id,
                "filename": metadata["filename"],
                "file_type": metadata["file_type"],
                "chunks_processed": metadata["chunks_processed"]
            }
            for file_id, metadata in uploaded_files.items()
        ]
    }

@app.delete("/files/{file_id}")
async def delete_file(file_id: str):
    """
    Delete a specific file and its embeddings
    """
    if file_id not in uploaded_files:
        raise HTTPException(status_code=404, detail="File ID not found")
    
    try:
        # Remove from vector store
        await vector_store.delete_file(file_id)
        
        # Remove file from disk
        file_path = Path(uploaded_files[file_id]["file_path"])
        if file_path.exists():
            file_path.unlink()
        
        # Remove from metadata
        del uploaded_files[file_id]
        
        return {"message": "File deleted successfully"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting file: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000) 