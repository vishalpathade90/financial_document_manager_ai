@'
from fastapi import FastAPI, Form, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timedelta
import uuid
import uvicorn
import random
import os

app = FastAPI(title="Financial Document Manager", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("uploads", exist_ok=True)

users = []
documents = []

sample_income = [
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

for i in range(15):
    documents.append({
        "id": i+1,
        "document_id": str(uuid.uuid4()),
        "title": f"Financial Report {i+1}",
        "company_name": random.choice(["TechCorp", "FinanceHub", "DataSystems", "GlobalInc"]),
        "document_type": random.choice(["invoice", "report", "contract"]),
        "amount": random.randint(5000, 50000),
        "file_name": None,
        "created_at": (datetime.now() - timedelta(days=random.randint(1, 365))).isoformat()
    })

@app.post("/auth/register")
def register(username: str = Form(...), email: str = Form(...), password: str = Form(...)):
    for user in users:
        if user["username"] == username:
            raise HTTPException(400, "Username exists")
    users.append({"username": username, "email": email, "password": password})
    return {"access_token": f"token_{username}", "token_type": "bearer"}

@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    if not users:
        users.append({"username": "admin", "email": "admin@test.com", "password": "admin123"})
    for user in users:
        if user["username"] == username and user["password"] == password:
            return {"access_token": f"token_{username}", "token_type": "bearer"}
    raise HTTPException(401, "Invalid credentials")

@app.post("/documents/upload")
async def upload_document(
    title: str = Form(...),
    company_name: str = Form(...),
    document_type: str = Form(...),
    content: str = Form(None),
    file: UploadFile = File(None)
):
    file_name = None
    file_path = None
    file_content = content
    
    if file:
        file_name = file.filename
        file_path = f"uploads/{uuid.uuid4()}_{file_name}"
        file_bytes = await file.read()
        with open(file_path, "wb") as f:
            f.write(file_bytes)
        if file_name.endswith('.txt'):
            file_content = file_bytes.decode('utf-8', errors='ignore')
        else:
            file_content = f"File uploaded: {file_name}"
    
    doc = {
        "id": len(documents) + 1,
        "document_id": str(uuid.uuid4()),
        "title": title,
        "company_name": company_name,
        "document_type": document_type,
        "amount": random.randint(5000, 50000),
        "file_name": file_name,
        "content": file_content,
        "created_at": datetime.now().isoformat()
    }
    documents.insert(0, doc)
    return {"message": "Uploaded", "document_id": doc["document_id"]}

@app.get("/documents")
def get_documents():
    return documents

@app.delete("/documents/{document_id}")
def delete_document(document_id: str):
    global documents
    for i, doc in enumerate(documents):
        if doc["document_id"] == document_id:
            if doc.get("file_path") and os.path.exists(doc["file_path"]):
                os.remove(doc["file_path"])
            documents.pop(i)
            return {"message": "Deleted"}
    raise HTTPException(404, "Not found")

@app.get("/financial/summary")
def get_summary():
    total_income = sum(m["income"] for m in sample_income)
    total_expense = sum(m["expense"] for m in sample_income)
    net_profit = total_income - total_expense
    return {
        "total_income": total_income,
        "total_expense": total_expense,
        "net_profit": net_profit,
        "profit_margin": (net_profit / total_income) * 100,
        "total_documents": len(documents)
    }

@app.get("/financial/chart-data")
def get_chart_data():
    return {
        "monthly": sample_income,
        "categories": [
            {"name": "Sales", "value": 350000},
            {"name": "Services", "value": 250000},
            {"name": "Consulting", "value": 150000},
            {"name": "Licensing", "value": 100000}
        ]
    }

@app.post("/rag/search")
def search(query: str):
    results = [d for d in documents if query.lower() in d["title"].lower()]
    return {"query": query, "results": results, "total": len(results)}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/")
def root():
    return {"message": "Financial Document Manager API", "version": "1.0.0"}

if __name__ == "__main__":
    print("\n" + "="*60)
    print("BACKEND RUNNING ON http://localhost:8000")
    print("="*60)
    print("Default Login: admin / admin123")
    print("="*60 + "\n")
    uvicorn.run(app, host="0.0.0.0", port=8000)
'@ | Out-File -FilePath "working_backend.py" -Encoding UTF8