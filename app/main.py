from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.config import settings
from app.database.database import init_db, SessionLocal
from app.routers.jobs import router as jobs_router
from app.routers.scheduler import router as scheduler_router
from app.services.recovery_service import recover_state
from app.routers.costs import router as costs_router


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Create missing database tables.
    init_db()

    # Recover existing state.
    db = SessionLocal()

    try:
        recovery_result = recover_state(db)
        print("Application recovery:", recovery_result)
    finally:
        db.close()

    yield



app = FastAPI(
    title=settings.APP_NAME,
    description="Centralized ML Job Scheduling and Cost Management",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(
    jobs_router,
    prefix="/api"
)

app.include_router(
    scheduler_router,
    prefix="/api"
)

app.include_router(
    costs_router,
    prefix=settings.API_PREFIX
)

@app.get("/api/health")
async def health_check():

    return {
        "status": "healthy"
    }


@app.get("/")
async def root():

    return {
        "message": "Welcome to Job Broker"
    }