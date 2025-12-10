"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import api_router
from config import get_settings
from db.session import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    settings = get_settings()
    print(f"Starting {settings.app_name}...")

    # Initialize database
    await init_db()

    yield

    # Shutdown
    print("Shutting down...")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        description="RAG Chatbot with hybrid search and streaming responses",
        version="1.0.0",
        lifespan=lifespan,
    )

    # Configure CORS - explicit origins and methods for security
    allowed_origins = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # Add production origins from environment if set
    if settings.debug is False:
        # In production, only allow explicitly configured origins
        # Set CORS_ORIGINS environment variable for production domains
        import os
        extra_origins = os.getenv("CORS_ORIGINS", "").split(",")
        allowed_origins.extend([o.strip() for o in extra_origins if o.strip()])

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
        max_age=600,  # Cache preflight requests for 10 minutes
    )

    # Include API router
    app.include_router(api_router, prefix="/api")

    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return {"status": "healthy", "app": settings.app_name}

    return app


# Create app instance
app = create_app()
