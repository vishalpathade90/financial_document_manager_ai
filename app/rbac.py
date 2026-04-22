from fastapi import HTTPException, Depends
from sqlalchemy.orm import Session
from app.models import User, Permission
from app.auth import get_current_user

# Permission definitions
PERMISSIONS = {
    "Admin": ["*"],  # Full access
    "Financial Analyst": [
        "document:create", "document:read", "document:update", "document:delete",
        "document:search", "rag:search", "rag:index"
    ],
    "Auditor": [
        "document:read", "document:review", "rag:search"
    ],
    "Client": [
        "document:read:own_company", "rag:search"
    ]
}

def check_permission(user: User, required_permission: str, db: Session = None, document_company: str = None):
    """Check if user has required permission"""
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    # Admin has all permissions
    for role in user.roles:
        if role.name == "Admin":
            return True
    
    # Check specific permissions
    for role in user.roles:
        role_permissions = PERMISSIONS.get(role.name, [])
        
        if "*" in role_permissions:
            return True
        
        if required_permission in role_permissions:
            return True
        
        # Check company-specific permissions
        if required_permission == "document:read:own_company" and document_company:
            if user.company_name == document_company:
                return True
    
    raise HTTPException(status_code=403, detail="Insufficient permissions")

def require_permission(permission: str):
    async def dependency(current_user: User = Depends(get_current_user), db: Session = None):
        check_permission(current_user, permission, db)
        return current_user
    return dependency