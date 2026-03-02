
# Try to use pysqlite3 if available (for linux systems with old sqlite3), else fallback to standard sqlite3
try:
    __import__('pysqlite3')
    import sys
    sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')
except ImportError:
    pass

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from backend.app.api.endpoints import router as api_router
from backend.app.core.config import settings
from backend.app.database import create_db_and_tables
import os

def create_application() -> FastAPI:
    application = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description="RAG Knowledge Base API"
    )

    # Initialize Database
    create_db_and_tables()

    # Mount static files
    os.makedirs("data", exist_ok=True)
    application.mount("/data", StaticFiles(directory="data"), name="data")

    # Configure CORS
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # In production, specify exact origins
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router, prefix="/api")
    
    return application

app = create_application()

@app.get("/")
async def root():
    return {"message": "Welcome to Intelligent Knowledge Base API", "docs": "/docs"}
