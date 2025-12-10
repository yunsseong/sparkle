"""Admin API module."""

from api.admin.auth import router as auth_router
from api.admin.documents import router as documents_router
from api.admin.settings import router as settings_router
from api.admin.evaluations import router as evaluations_router

__all__ = [
    "auth_router",
    "documents_router",
    "settings_router",
    "evaluations_router",
]
