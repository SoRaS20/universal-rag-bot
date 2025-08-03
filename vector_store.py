import os
import asyncio
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import numpy as np

class VectorStore:
    def __init__(self):
        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(
            path="./chroma_db",
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Create or get collection
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"}
        )
        
        # Initialize sentence transformer for embeddings
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
    async def add_documents(self, chunks: List[Dict[str, Any]], file_id: str, filename: str):
        """
        Add document chunks to the vector store
        """
        try:
            # Prepare documents for ChromaDB
            documents = []
            metadatas = []
            ids = []
            
            for i, chunk in enumerate(chunks):
                chunk_id = f"{file_id}_{i}"
                
                documents.append(chunk["content"])
                metadatas.append({
                    "file_id": file_id,
                    "filename": filename,
                    "chunk_index": chunk["metadata"]["chunk_index"],
                    "page": chunk["metadata"].get("page", "N/A"),
                    "word_count": chunk["metadata"]["word_count"]
                })
                ids.append(chunk_id)
            
            # Add to ChromaDB
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            
            print(f"Added {len(chunks)} chunks from {filename} to vector store")
            
        except Exception as e:
            raise Exception(f"Error adding documents to vector store: {str(e)}")
    
    async def search(self, query: str, file_id: Optional[str] = None, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for similar documents
        """
        try:
            # Prepare where clause for file-specific search
            where_clause = None
            if file_id:
                where_clause = {"file_id": file_id}
            
            # Search in ChromaDB
            results = self.collection.query(
                query_texts=[query],
                n_results=top_k,
                where=where_clause,
                include=["documents", "metadatas", "distances"]
            )
            
            # Format results
            formatted_results = []
            if results["documents"] and results["documents"][0]:
                for i, (doc, metadata, distance) in enumerate(zip(
                    results["documents"][0],
                    results["metadatas"][0],
                    results["distances"][0]
                )):
                    # Convert distance to similarity score (1 - distance)
                    similarity_score = 1 - distance
                    
                    formatted_results.append({
                        "content": doc,
                        "metadata": metadata,
                        "similarity_score": similarity_score
                    })
            
            return formatted_results
            
        except Exception as e:
            raise Exception(f"Error searching vector store: {str(e)}")
    
    async def delete_file(self, file_id: str):
        """
        Delete all chunks for a specific file
        """
        try:
            # Delete from ChromaDB
            self.collection.delete(
                where={"file_id": file_id}
            )
            
            print(f"Deleted all chunks for file_id: {file_id}")
            
        except Exception as e:
            raise Exception(f"Error deleting file from vector store: {str(e)}")
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector store
        """
        try:
            count = self.collection.count()
            
            # Get unique files
            results = self.collection.get(include=["metadatas"])
            unique_files = set()
            for metadata in results["metadatas"]:
                unique_files.add(metadata["file_id"])
            
            return {
                "total_chunks": count,
                "unique_files": len(unique_files),
                "collection_name": self.collection.name
            }
            
        except Exception as e:
            raise Exception(f"Error getting collection stats: {str(e)}")
    
    async def clear_all(self):
        """
        Clear all documents from the vector store
        """
        try:
            self.client.delete_collection("documents")
            self.collection = self.client.create_collection(
                name="documents",
                metadata={"hnsw:space": "cosine"}
            )
            print("Cleared all documents from vector store")
            
        except Exception as e:
            raise Exception(f"Error clearing vector store: {str(e)}") 