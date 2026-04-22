from fastapi import APIRouter

router = APIRouter()

# Import and include sub-routers here
from .documents import router as documents_router

router.include_router(documents_router, prefix="/documents", tags=["documents"])