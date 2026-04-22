from fastapi import HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict
import re
from app.services.embedding_service import EmbeddingService
from app.services.reranking_service import RerankingService

class RAGService:
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.reranking_service = RerankingService()
    
    def extract_text_from_file(self, file_path: str) -> str:
        """Extract text from various file formats"""
        if file_path.endswith('.pdf'):
            return self._extract_from_pdf(file_path)
        elif file_path.endswith('.docx'):
            return self._extract_from_docx(file_path)
        elif file_path.endswith('.txt'):
            return self._extract_from_txt(file_path)
        else:
            return ""
    
    def _extract_from_pdf(self, file_path: str) -> str:
        try:
            import PyPDF2
            text = ""
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text()
            return text
        except:
            return ""
    
    def _extract_from_docx(self, file_path: str) -> str:
        try:
            from docx import Document
            doc = Document(file_path)
            return "\n".join([paragraph.text for paragraph in doc.paragraphs])
        except:
            return ""
    
    def _extract_from_txt(self, file_path: str) -> str:
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except:
            return ""
    
    def split_into_chunks(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """Split text into semantic chunks"""
        # Clean text
        text = re.sub(r'\s+', ' ', text)
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        chunks = []
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            sentence_length = len(sentence.split())
            
            if current_length + sentence_length > chunk_size and current_chunk:
                chunk_text = ' '.join(current_chunk)
                chunks.append(chunk_text)
                
                # Keep overlap
                overlap_words = current_chunk[-overlap:] if overlap > 0 else []
                current_chunk = overlap_words
                current_length = len(overlap_words)
            
            current_chunk.append(sentence)
            current_length += sentence_length
        
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        return chunks
    
    async def index_document(self, db: Session, document_id: str, file_path: str, metadata: Dict):
        """Generate embeddings and store in vector DB"""
        # Extract text from file
        text = self.extract_text_from_file(file_path)
        
        if not text:
            raise HTTPException(status_code=400, detail="Could not extract text from file")
        
        # Split into semantic chunks
        chunks = self.split_into_chunks(text)
        
        # Store embeddings
        num_chunks = self.embedding_service.store_document_chunks(document_id, chunks, metadata)
        
        return {
            "document_id": document_id,
            "chunks_created": num_chunks,
            "status": "indexed"
        }
    
    async def semantic_search(self, query: str, limit: int = 20, rerank: bool = True) -> Dict:
        """Perform semantic search with optional reranking"""
        # Initial vector search
        initial_results = self.embedding_service.search_similar(query, limit=limit)
        
        if not initial_results:
            return {"query": query, "results": [], "total": 0}
        
        # Rerank if requested
        if rerank and len(initial_results) > 5:
            final_results = self.reranking_service.rerank(query, initial_results, top_k=5)
        else:
            final_results = initial_results[:5]
        
        return {
            "query": query,
            "results": final_results,
            "total": len(final_results)
        }
    
    async def remove_document_embeddings(self, document_id: str):
        """Remove document embeddings from vector DB"""
        deleted_count = self.embedding_service.delete_document_chunks(document_id)
        
        return {
            "document_id": document_id,
            "embeddings_removed": deleted_count,
            "status": "removed"
        }