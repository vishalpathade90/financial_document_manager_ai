import chromadb
from sentence_transformers import SentenceTransformer
from typing import List, Dict
import uuid

class EmbeddingService:
    def __init__(self):
        # ChromaDB uses local file storage - no Docker!
        self.client = chromadb.PersistentClient(path="./chroma_db")
        self.collection = self.client.get_or_create_collection(
            name="financial_documents",
            metadata={"hnsw:space": "cosine"}
        )
        self.model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for texts"""
        return self.model.encode(texts).tolist()
    
    def store_document_chunks(self, document_id: str, chunks: List[str], metadata: Dict):
        """Store document chunks in ChromaDB"""
        embeddings = self.generate_embeddings(chunks)
        
        ids = [f"{document_id}_{i}" for i in range(len(chunks))]
        
        self.collection.add(
            embeddings=embeddings,
            documents=chunks,
            metadatas=[metadata] * len(chunks),
            ids=ids
        )
        
        return len(chunks)
    
    def search_similar(self, query: str, limit: int = 20) -> List[Dict]:
        """Search for similar chunks"""
        query_embedding = self.generate_embeddings([query])
        
        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=limit
        )
        
        if not results['ids'] or not results['ids'][0]:
            return []
        
        return [
            {
                "score": 1 - distance,  # Chroma uses distance, convert to similarity
                "document_id": doc_id.split('_')[0],
                "chunk_index": int(doc_id.split('_')[1]) if '_' in doc_id else 0,
                "text": doc,
                "metadata": meta
            }
            for distance, doc_id, doc, meta in zip(
                results['distances'][0],
                results['ids'][0],
                results['documents'][0],
                results['metadatas'][0]
            )
        ]
    
    def delete_document_chunks(self, document_id: str):
        """Delete all chunks for a document"""
        # Get all IDs for this document
        results = self.collection.get()
        ids_to_delete = [id for id in results['ids'] if id.startswith(f"{document_id}_")]
        
        if ids_to_delete:
            self.collection.delete(ids=ids_to_delete)
        
        return len(ids_to_delete)