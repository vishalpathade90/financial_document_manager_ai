from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
from app.api import auth, documents, roles, rag
from app.models import User, Role, Permission
# Add this import
from app.api import financial

# Add this line with other routers
app.include_router(financial.router)

# Create tables
Base.metadata.create_all(bind=engine)

# Initialize default roles and permissions
def init_default_roles():
    from sqlalchemy.orm import Session
    from app.database import SessionLocal
    
    db = SessionLocal()
    
    # Create default permissions
    permissions_data = [
        ("document:create", "document", "create"),
        ("document:read", "document", "read"),
        ("document:update", "document", "update"),
        ("document:delete", "document", "delete"),
        ("document:search", "document", "search"),
        ("document:review", "document", "review"),
        ("rag:search", "rag", "search"),
        ("rag:index", "rag", "index"),
        ("role:create", "role", "create"),
        ("role:assign", "role", "assign"),
        ("role:read", "role", "read"),
        ("permission:read", "permission", "read"),
    ]
    
    for name, resource, action in permissions_data:
        perm = db.query(Permission).filter(Permission.name == name).first()
        if not perm:
            db.add(Permission(name=name, resource=resource, action=action))
    
    db.commit()
    
    # Create default roles
    roles_data = {
        "Admin": ["*"],
        "Financial Analyst": ["document:create", "document:read", "document:update", "document:delete", "document:search", "rag:search", "rag:index"],
        "Auditor": ["document:read", "document:review", "rag:search"],
        "Client": ["document:read", "rag:search"]
    }
    
    for role_name, perm_names in roles_data.items():
        role = db.query(Role).filter(Role.name == role_name).first()
        if not role:
            role = Role(name=role_name, description=f"{role_name} role")
            db.add(role)
            db.commit()
            
            if perm_names == ["*"]:
                # Admin gets all permissions
                all_perms = db.query(Permission).all()
                role.permissions.extend(all_perms)
            else:
                for perm_name in perm_names:
                    perm = db.query(Permission).filter(Permission.name == perm_name).first()
                    if perm:
                        role.permissions.append(perm)
    
    db.commit()
    db.close()

# Initialize roles on startup
init_default_roles()

app = FastAPI(
    title="Financial Document Management System",
    description="AI-powered financial document management with semantic search",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(roles.router)
app.include_router(rag.router)

@app.get("/")
async def root():
    return {
        "message": "Financial Document Management System",
        "version": "1.0.0",
        "endpoints": {
            "auth": "/auth",
            "documents": "/documents",
            "roles": "/roles",
            "rag": "/rag"
        }
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}