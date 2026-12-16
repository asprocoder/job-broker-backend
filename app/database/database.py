from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.config import settings


# SQLAlchemy base class
class Base(DeclarativeBase):
    pass


# Create database engine
connect_args = {}

if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}


engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False
)


# Enable SQLite foreign key constraints
if settings.DATABASE_URL.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):

        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


# Database session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


# Dependency for FastAPI endpoints
def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# Initialize database tables
def init_db():

    # Import models so SQLAlchemy registers them.
    from app.models import job, node, billing, job_event

    Base.metadata.create_all(bind=engine)