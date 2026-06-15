"""Second Life Commerce — FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routers.returns import router as returns_router
from app.services.file_storage import ensure_upload_directory

# Ensure the uploads directory exists before mounting StaticFiles
ensure_upload_directory()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: runs startup and shutdown logic."""
    yield


app = FastAPI(
    title="Second Life Commerce",
    description="AI-powered Circular Commerce Intelligence System",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
import os
allowed_origins_env = os.getenv("ALLOWED_ORIGINS")
if allowed_origins_env:
    cors_origins = [origin.strip() for origin in allowed_origins_env.split(",") if origin.strip()]
else:
    cors_origins = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register routers
app.include_router(returns_router, prefix="/api")

# Serve uploaded media files
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")



@app.get("/health")
async def health_check():
    """Basic health check endpoint."""
    return {"status": "healthy", "service": "second-life-commerce"}


if __name__ == "__main__":
    import uvicorn
    import os
    current_dir = os.path.dirname(os.path.abspath(__file__))
    app_dir = os.path.join(current_dir, "app")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True, reload_dirs=[app_dir])
