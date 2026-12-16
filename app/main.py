from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.config import settings
from app.database.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Initialize database during application startup
    init_db()

    yield



app = FastAPI(
    title=settings.APP_NAME,
    description="Centralized ML Job Scheduling and Cost Management",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/api/health")
async def health_check():

    return {
        "status": "healthy"
    }


@app.get("/")
async def root():

    return {
        "message": "Welcome to Northwind Job Broker"
    }