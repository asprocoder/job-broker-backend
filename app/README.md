# Northwind Job Broker

A centralized job scheduling and cloud cost management service.

## Technology Stack

- Python 3.10+
- FastAPI
- SQLAlchemy 2.x
- SQLite
- Pytest

## Setup

Create virtual environment:

python -m venv venv

Activate:

source venv/bin/activate

Install dependencies:

pip install -r requirements.txt

## Run Application

uvicorn app.main:app --reload

## API Documentation

Swagger UI:

http://127.0.0.1:8000/docs

Health Check:

GET http://127.0.0.1:8000/api/health

## Run Tests

pytest -v

## Database

SQLite database:

job_broker.db

Tables:

- jobs
- nodes
- node_billing
- job_events