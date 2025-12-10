"""API routes module."""

from fastapi import APIRouter

from api.chat import router as chat_router
from api.conversations import router as conversations_router
from api.admin.auth import router as admin_auth_router
from api.admin.documents import router as documents_router
from api.admin.settings import router as settings_router
from api.admin.evaluations import router as evaluations_router

# Create main API router
api_router = APIRouter()

# Include routers
api_router.include_router(chat_router, tags=["chat"])
api_router.include_router(conversations_router, prefix="/conversations", tags=["conversations"])
api_router.include_router(admin_auth_router, prefix="/admin", tags=["admin"])
api_router.include_router(documents_router, prefix="/admin/documents", tags=["documents"])
api_router.include_router(settings_router, prefix="/admin/settings", tags=["settings"])
api_router.include_router(evaluations_router, prefix="/admin/evaluations", tags=["evaluations"])

__all__ = ["api_router"]
