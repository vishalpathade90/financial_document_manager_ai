from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid
import os
from app.database import get_db
from app.models import Document, DocumentType, User
from app.schemas import DocumentCreate, DocumentResponse, DocumentUpdate, DocumentSearch
from app.auth import get_current_user
from app.rbac import check_permission
from app.services.rag_service import RAGService
from app.config import settings

router = APIRouter(prefix="/documents", tags=["documents"])
rag_service = RAGService()

# Create upload directory
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    title: str = Form(...),
    company_name: str = Form(...),
    document_type: DocumentType = Form(...),
    content: str = Form(None),
    file: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upload a financial document"""
    # Check permission
    check_permission(current_user, "document:create", db)
    
    # Save file if uploaded
    file_path = None
    file_name = None
    file_size = None
    extracted_content = content
    
    if file:
        file_name = file.filename
        file_path = f"{settings.UPLOAD_DIR}/{uuid.uuid4()}_{file_name}"
        file_size = file.size
        
        # Save file
        with open(file_path, "wb") as f:
            content_data = await file.read()
            f.write(content_data)
        
        # Extract text from file
        extracted_content = rag_service.extract_text_from_file(file_path)
    
    # Create document
    document = Document(
        document_id=str(uuid.uuid4()),
        title=title,
        company_name=company_name,
        document_type=document_type,
        file_path=file_path,
        file_name=file_name,
        file_size=file_size,
        content_text=extracted_content,
        uploaded_by=current_user.id
    )
    
    db.add(document)
    db.commit()
    db.refresh(document)
    
    # Index document for semantic search
    if extracted_content:
        metadata = {
            "title": title,
            "company_name": company_name,
            "document_type": document_type.value,
            "uploaded_by": current_user.username
        }
        await rag_service.index_document(db, document.document_id, file_path, metadata)
    
    return document

@router.get("/", response_model=List[DocumentResponse])
def get_all_documents(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve all documents with permission check"""
    check_permission(current_user, "document:read", db)
    
    # Clients can only see their company's documents
    if any(role.name == "Client" for role in current_user.roles):
        documents = db.query(Document).filter(
            Document.company_name == current_user.company_name
        ).offset(skip).limit(limit).all()
    else:
        documents = db.query(Document).offset(skip).limit(limit).all()
    
    return documents

@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve document details"""
    document = db.query(Document).filter(Document.document_id == document_id).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Check permission
    check_permission(current_user, "document:read", db, document.company_name)
    
    return document

@router.put("/{document_id}", response_model=DocumentResponse)
def update_document(
    document_id: str,
    document_update: DocumentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update document metadata"""
    document = db.query(Document).filter(Document.document_id == document_id).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    check_permission(current_user, "document:update", db, document.company_name)
    
    update_data = document_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(document, key, value)
    
    db.commit()
    db.refresh(document)
    
    return document

@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a document"""
    document = db.query(Document).filter(Document.document_id == document_id).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    check_permission(current_user, "document:delete", db, document.company_name)
    
    # Delete file if exists
    if document.file_path and os.path.exists(document.file_path):
        os.remove(document.file_path)
    
    # Remove from vector database
    import asyncio
    asyncio.create_task(rag_service.remove_document_embeddings(document_id))
    
    db.delete(document)
    db.commit()
    
    return {"message": "Document deleted successfully"}

@router.get("/search/metadata")
def search_by_metadata(
    company_name: Optional[str] = None,
    document_type: Optional[DocumentType] = None,
    title: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Search documents by metadata"""
    check_permission(current_user, "document:search", db)
    
    query = db.query(Document)
    
    if company_name:
        query = query.filter(Document.company_name.contains(company_name))
    if document_type:
        query = query.filter(Document.document_type == document_type)
    if title:
        query = query.filter(Document.title.contains(title))
    
    # Clients can only see their company's documents
    if any(role.name == "Client" for role in current_user.roles):
        query = query.filter(Document.company_name == current_user.company_name)
    
    return query.all()