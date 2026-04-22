from fastapi import FastAPI, Form, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from passlib.context import CryptContext
from jose import jwt
from datetime import datetime, timedelta
import uuid

DATABASE_URL = "sqlite:///./financial_docs.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = "secret-key-2024"
ALGORITHM = "HS256"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True)
    email = Column(String)
    hashed_password = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    document_id = Column(String, unique=True)
    title = Column(String)
    company_name = Column(String)
    document_type = Column(String)
    content_text = Column(Text)
    uploaded_by = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def hash_password(password):
    return pwd_context.hash(password)

def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)

def create_token(username):
    expire = datetime.utcnow() + timedelta(minutes=30)
    return jwt.encode({"sub": username, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)

@app.post("/auth/register")
async def register(username: str = Form(...), email: str = Form(...), password: str = Form(...), db=Depends(get_db)):
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        raise HTTPException(400, "Username exists")
    user = User(username=username, email=email, hashed_password=hash_password(password))
    db.add(user)
    db.commit()
    return {"access_token": create_token(username), "token_type": "bearer"}

@app.post("/auth/login")
async def login(username: str = Form(...), password: str = Form(...), db=Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(401, "Invalid credentials")
    return {"access_token": create_token(username), "token_type": "bearer"}

@app.post("/documents/upload")
async def upload(title: str = Form(...), company_name: str = Form(...), document_type: str = Form(...), content: str = Form(None), db=Depends(get_db)):
    doc = Document(
        document_id=str(uuid.uuid4()),
        title=title,
        company_name=company_name,
        document_type=document_type,
        content_text=content or "",
        uploaded_by="user"
    )
    db.add(doc)
    db.commit()
    return {"message": "Uploaded", "document_id": doc.document_id}

@app.get("/documents")
async def get_documents(db=Depends(get_db)):
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    return [{"id": d.id, "document_id": d.document_id, "title": d.title, "company_name": d.company_name, "document_type": d.document_type, "created_at": str(d.created_at)} for d in docs]

@app.post("/rag/search")
async def search(query: str, limit: int = 10, db=Depends(get_db)):
    docs = db.query(Document).filter(Document.title.contains(query) | Document.content_text.contains(query)).limit(limit).all()
    return {"query": query, "results": [{"title": d.title, "company_name": d.company_name, "text": d.content_text[:200] if d.content_text else ""} for d in docs]}

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.get("/")
async def root():
    return {"message": "API is running"}

if __name__ == "__main__":
    import uvicorn
    print("=" * 50)
    print("🚀 Backend running on http://localhost:8000")
    print("=" * 50)
    uvicorn.run(app, host="0.0.0.0", port=8000)
