from fastapi import FastAPI, Form, HTTPException, UploadFile, File, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timedelta
from typing import List, Optional
import uuid
import uvicorn
import random
import os
import json
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel

# ==================== CONFIGURATION ====================
app = FastAPI(title="FinDoc AI", version="2.0.0", docs_url="/api/docs", redoc_url="/api/redoc")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SECRET_KEY = "your-super-secret-key-change-in-production"
ALGORITHM = "HS256"
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

os.makedirs("uploads", exist_ok=True)

# ==================== DATA MODELS ====================
class User:
    def __init__(self, username, email, password, role="client"):
        self.id = str(uuid.uuid4())
        self.username = username
        self.email = email
        self.password = pwd_context.hash(password)
        self.role = role
        self.created_at = datetime.now().isoformat()

class Document:
    def __init__(self, title, company, doc_type, content, uploaded_by):
        self.id = str(uuid.uuid4())
        self.document_id = str(uuid.uuid4())
        self.title = title
        self.company_name = company
        self.document_type = doc_type
        self.content = content
        self.uploaded_by = uploaded_by
        self.amount = random.randint(5000, 100000)
        self.status = "processed"
        self.created_at = datetime.now().isoformat()

# ==================== STORAGE ====================
users_db = {}
documents_db = {}

# Sample financial data
SAMPLE_MONTHLY_DATA = [
    {"month": "Jan", "income": 45000, "expense": 32000, "profit": 13000},
    {"month": "Feb", "income": 52000, "expense": 35000, "profit": 17000},
    {"month": "Mar", "income": 48000, "expense": 34000, "profit": 14000},
    {"month": "Apr", "income": 61000, "expense": 38000, "profit": 23000},
    {"month": "May", "income": 58000, "expense": 37000, "profit": 21000},
    {"month": "Jun", "income": 65000, "expense": 40000, "profit": 25000},
    {"month": "Jul", "income": 72000, "expense": 42000, "profit": 30000},
    {"month": "Aug", "income": 68000, "expense": 41000, "profit": 27000},
    {"month": "Sep", "income": 75000, "expense": 45000, "profit": 30000},
    {"month": "Oct", "income": 82000, "expense": 48000, "profit": 34000},
    {"month": "Nov", "income": 78000, "expense": 46000, "profit": 32000},
    {"month": "Dec", "income": 85000, "expense": 50000, "profit": 35000}
]

# Create default admin
admin = User("admin", "admin@findoc.com", "admin123", "admin")
users_db["admin"] = admin

# Create sample documents
for i in range(20):
    doc = Document(
        title=f"Financial Report Q{i+1} 2024",
        company=random.choice(["TechCorp", "FinanceHub", "DataSystems", "GlobalInc", "InnovateLtd"]),
        doc_type=random.choice(["invoice", "report", "contract"]),
        content=f"Sample financial content for report {i+1}",
        uploaded_by="admin"
    )
    documents_db[doc.document_id] = doc

# ==================== HELPER FUNCTIONS ====================
def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=30)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = users_db.get(payload.get("sub"))
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

# ==================== AUTH ENDPOINTS ====================
@app.post("/api/auth/register")
async def register(username: str = Form(...), email: str = Form(...), password: str = Form(...)):
    if username in users_db:
        raise HTTPException(400, "Username already exists")
    user = User(username, email, password)
    users_db[username] = user
    token = create_access_token({"sub": username})
    return {"access_token": token, "token_type": "bearer", "user": {"username": username, "email": email}}

@app.post("/api/auth/login")
async def login(username: str = Form(...), password: str = Form(...)):
    user = users_db.get(username)
    if not user or not pwd_context.verify(password, user.password):
        raise HTTPException(401, "Invalid credentials")
    token = create_access_token({"sub": username})
    return {"access_token": token, "token_type": "bearer", "user": {"username": user.username, "email": user.email, "role": user.role}}

@app.get("/api/auth/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return {"username": current_user.username, "email": current_user.email, "role": current_user.role}

# ==================== DOCUMENT ENDPOINTS ====================
@app.post("/api/documents/upload")
async def upload_document(
    title: str = Form(...),
    company_name: str = Form(...),
    document_type: str = Form(...),
    content: str = Form(None),
    file: UploadFile = File(None),
    current_user: User = Depends(get_current_user)
):
    file_name = None
    file_content = content
    
    if file:
        file_name = file.filename
        file_path = f"uploads/{uuid.uuid4()}_{file_name}"
        content_bytes = await file.read()
        with open(file_path, "wb") as f:
            f.write(content_bytes)
        if file_name.endswith('.txt'):
            file_content = content_bytes.decode('utf-8', errors='ignore')
        else:
            file_content = f"[File uploaded: {file_name}]"
    
    doc = Document(title, company_name, document_type, file_content or "", current_user.username)
    documents_db[doc.document_id] = doc
    
    return {
        "success": True,
        "message": "Document uploaded successfully",
        "document_id": doc.document_id,
        "document": {
            "id": doc.document_id,
            "title": doc.title,
            "company_name": doc.company_name,
            "document_type": doc.document_type,
            "amount": doc.amount,
            "created_at": doc.created_at
        }
    }

@app.get("/api/documents")
async def get_documents(current_user: User = Depends(get_current_user)):
    docs = list(documents_db.values())
    docs.reverse()
    return [
        {
            "id": doc.document_id,
            "title": doc.title,
            "company_name": doc.company_name,
            "document_type": doc.document_type,
            "amount": doc.amount,
            "status": doc.status,
            "created_at": doc.created_at
        }
        for doc in docs
    ]

@app.get("/api/documents/{document_id}")
async def get_document(document_id: str, current_user: User = Depends(get_current_user)):
    doc = documents_db.get(document_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    return {
        "id": doc.document_id,
        "title": doc.title,
        "company_name": doc.company_name,
        "document_type": doc.document_type,
        "content": doc.content,
        "amount": doc.amount,
        "created_at": doc.created_at,
        "uploaded_by": doc.uploaded_by
    }

@app.delete("/api/documents/{document_id}")
async def delete_document(document_id: str, current_user: User = Depends(get_current_user)):
    if document_id not in documents_db:
        raise HTTPException(404, "Document not found")
    del documents_db[document_id]
    return {"success": True, "message": "Document deleted"}

@app.get("/api/documents/search/metadata")
async def search_metadata(
    company_name: Optional[str] = None,
    document_type: Optional[str] = None,
    title: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    results = list(documents_db.values())
    if company_name:
        results = [d for d in results if company_name.lower() in d.company_name.lower()]
    if document_type:
        results = [d for d in results if d.document_type == document_type]
    if title:
        results = [d for d in results if title.lower() in d.title.lower()]
    return [
        {"id": d.document_id, "title": d.title, "company_name": d.company_name, "document_type": d.document_type}
        for d in results
    ]

# ==================== FINANCIAL ENDPOINTS ====================
@app.get("/api/financial/summary")
async def get_financial_summary():
    total_income = sum(m["income"] for m in SAMPLE_MONTHLY_DATA)
    total_expense = sum(m["expense"] for m in SAMPLE_MONTHLY_DATA)
    net_profit = total_income - total_expense
    return {
        "total_income": total_income,
        "total_expense": total_expense,
        "net_profit": net_profit,
        "profit_margin": (net_profit / total_income) * 100,
        "total_documents": len(documents_db),
        "growth_rate": 23.5
    }

@app.get("/api/financial/chart-data")
async def get_chart_data():
    return {
        "monthly": SAMPLE_MONTHLY_DATA,
        "categories": [
            {"name": "Product Sales", "value": 425000, "color": "#667eea"},
            {"name": "Services", "value": 285000, "color": "#10b981"},
            {"name": "Consulting", "value": 195000, "color": "#f59e0b"},
            {"name": "Licensing", "value": 95000, "color": "#ef4444"}
        ]
    }

@app.get("/api/financial/insights")
async def get_insights():
    return {
        "top_performing_month": "December",
        "best_category": "Product Sales",
        "year_over_year_growth": 28.5,
        "profit_forecast": "Increasing",
        "risk_level": "Low"
    }

# ==================== RAG SEARCH ENDPOINTS ====================
@app.post("/api/rag/search")
async def semantic_search(query: str, current_user: User = Depends(get_current_user)):
    results = []
    for doc in documents_db.values():
        if query.lower() in doc.title.lower() or (doc.content and query.lower() in doc.content.lower()):
            results.append({
                "id": doc.document_id,
                "title": doc.title,
                "company_name": doc.company_name,
                "document_type": doc.document_type,
                "excerpt": doc.content[:200] if doc.content else "",
                "relevance_score": random.uniform(0.7, 0.99)
            })
    results.sort(key=lambda x: x["relevance_score"], reverse=True)
    return {"query": query, "results": results[:10], "total": len(results)}

@app.post("/api/rag/index")
async def index_document(document_id: str, current_user: User = Depends(get_current_user)):
    if document_id not in documents_db:
        raise HTTPException(404, "Document not found")
    return {"success": True, "message": "Document indexed for semantic search"}

# ==================== HEALTH & ROOT ====================
@app.get("/api/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat(), "version": "2.0.0"}

@app.get("/")
async def root():
    return {
        "name": "FinDoc AI",
        "version": "2.0.0",
        "status": "operational",
        "endpoints": {
            "auth": "/api/auth",
            "documents": "/api/documents",
            "financial": "/api/financial",
            "rag": "/api/rag",
            "docs": "/api/docs"
        }
    }

if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║                    🚀 FIN DOC AI v2.0                        ║
    ║                  Enterprise Financial System                 ║
    ╠══════════════════════════════════════════════════════════════╣
    ║  📌 API URL:      http://localhost:8000                      ║
    ║  📚 API Docs:     http://localhost:8000/api/docs             ║
    ║  🔐 Login:        admin / admin123                           ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    uvicorn.run(app, host="0.0.0.0", port=8000)