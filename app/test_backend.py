@'
from fastapi import FastAPI, Form
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "healthy", "message": "Backend is running!"}

@app.post("/auth/register")
def register(username: str = Form(...), email: str = Form(...), password: str = Form(...)):
    print(f"✅ Registration: {username}")
    return {
        "access_token": "test-token-123",
        "token_type": "bearer",
        "message": f"Welcome {username}!"
    }

@app.post("/auth/login")
def login(username: str = Form(...), password: str = Form(...)):
    print(f"🔐 Login: {username}")
    return {
        "access_token": "test-token-456",
        "token_type": "bearer"
    }

if __name__ == "__main__":
    print("🚀 Starting backend on http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
'@ | Out-File -FilePath "test_backend.py" -Encoding UTF8