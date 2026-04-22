from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Document
from app.schemas import SearchQuery, SearchResponse
from app.auth import get_current_user
from app.rbac import check_permission
from app.services.rag_service import RAGService

router = APIRouter(prefix="/rag", tags=["rag"])
rag_service = RAGService()

@router.post("/index-document")
async def index_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generate embeddings and store in vector DB"""
    check_permission(current_user, "rag:index", db)
    
    document = db.query(Document).filter(Document.document_id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if not document.file_path:
        raise HTTPException(status_code=400, detail="Document has no file to index")
    
    metadata = {
        "title": document.title,
        "company_name": document.company_name,
        "document_type": document.document_type.value,
        "uploaded_by": current_user.username
    }
    
    result = await rag_service.index_document(db, document_id, document.file_path, metadata)
    return result

@router.post("/search", response_model=SearchResponse)
async def semantic_search(
    search_query: SearchQuery,
    current_user: User = Depends(get_current_user)
):
    """Perform semantic search across all documents"""
    check_permission(current_user, "rag:search", db=None)
    
    result = await rag_service.semantic_search(
        search_query.query,
        limit=search_query.limit,
        rerank=True
    )
    
    return result

@router.delete("/remove-document/{document_id}")
async def remove_document_embeddings(
    document_id: str,
    current_user: User = Depends(get_current_user)
):
    """Remove document embeddings from vector DB"""
    check_permission(current_user, "rag:index", db=None)
    
    result = await rag_service.remove_document_embeddings(document_id)
    return result

@router.get("/context/{document_id}")
async def get_document_context(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve document context from vector DB"""
    check_permission(current_user, "document:read", db)
    
    # Get all chunks for this document
    results = rag_service.embedding_service.search_similar("", limit=1000)
    document_chunks = [r for r in results if r["document_id"] == document_id]
    
    # Sort by chunk index
    document_chunks.sort(key=lambda x: x["chunk_index"])
    
    return {
        "document_id": document_id,
        "total_chunks": len(document_chunks),
        "chunks": document_chunks[:10]  # Return first 10 chunks
    }