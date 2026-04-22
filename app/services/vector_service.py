import chromadb
from sentence_transformers import SentenceTransformer
import uuid

class VectorService:
    def __init__(self):
        # ChromaDB uses local file storage - no Docker!
        self.client = chromadb.PersistentClient(path="./vector_db")
        self.collection = self.client.get_or_create_collection("financial_docs")
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
    
    def add_document(self, doc_id, text, metadata):
        """Add document to vector database"""
        embedding = self.model.encode(text).tolist()
        
        self.collection.add(
            embeddings=[embedding],
            documents=[text],
            metadatas=[metadata],
            ids=[doc_id]
        )
        return True
    
    def search(self, query, limit=5):
        """Search for similar documents"""
        query_embedding = self.model.encode(query).tolist()
        
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=limit
        )
        
        return results