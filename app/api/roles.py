from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models import User, Role, Permission
from app.schemas import RoleCreate, RoleResponse, AssignRole
from app.auth import get_current_user
from app.rbac import check_permission

router = APIRouter(prefix="/roles", tags=["roles"])

@router.post("/create", response_model=RoleResponse)
def create_role(
    role_data: RoleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new role (Admin only)"""
    check_permission(current_user, "role:create", db)
    
    # Check if role exists
    existing = db.query(Role).filter(Role.name == role_data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Role already exists")
    
    # Create role
    role = Role(name=role_data.name, description=role_data.description)
    db.add(role)
    db.commit()
    db.refresh(role)
    
    # Add permissions
    for perm_name in role_data.permissions:
        permission = db.query(Permission).filter(Permission.name == perm_name).first()
        if permission:
            role.permissions.append(permission)
    
    db.commit()
    
    return role

@router.post("/assign-role")
def assign_role_to_user(
    assignment: AssignRole,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Assign role to user (Admin only)"""
    check_permission(current_user, "role:assign", db)
    
    user = db.query(User).filter(User.id == assignment.user_id).first()
    role = db.query(Role).filter(Role.id == assignment.role_id).first()
    
    if not user or not role:
        raise HTTPException(status_code=404, detail="User or role not found")
    
    user.roles.append(role)
    db.commit()
    
    return {"message": "Role assigned successfully"}

@router.get("/users/{user_id}/roles")
def get_user_roles(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get roles assigned to user"""
    check_permission(current_user, "role:read", db)
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return [{"id": role.id, "name": role.name, "description": role.description} for role in user.roles]

@router.get("/users/{user_id}/permissions")
def get_user_permissions(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """View user permissions"""
    check_permission(current_user, "permission:read", db)
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    permissions = set()
    for role in user.roles:
        for permission in role.permissions:
            permissions.add(f"{permission.resource}:{permission.action}")
    
    return {"user_id": user_id, "username": user.username, "permissions": list(permissions)}