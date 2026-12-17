#Job Broker

A GPU-aware job scheduling and resource management system built with **FastAPI, Python, SQLAlchemy, and SQLite**.

The Job Broker accepts jobs from multiple teams, schedules them onto GPU-enabled compute nodes, manages resource allocation, tracks infrastructure costs, and preserves application state across restarts.

The project simulates cloud GPU infrastructure through a fake provider, allowing scheduling, resource management, and billing workflows to be tested without requiring actual cloud resources.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Requirements](#requirements)
- [Installation and Setup](#installation-and-setup)
- [Environment Configuration](#environment-configuration)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [API Endpoints](#api-endpoints)
- [Job Scheduling Workflow](#job-scheduling-workflow)
- [Scheduling and Fairness](#scheduling-and-fairness)
- [Node and GPU Management](#node-and-gpu-management)
- [Idle Node Management](#idle-node-management)
- [Persistence and Restart Recovery](#persistence-and-restart-recovery)
- [Cost Tracking](#cost-tracking)
- [Testing](#testing)
- [Future Improvements](#future-improvements)

---

## Project Overview

The Job Broker is designed to manage GPU-intensive workloads submitted by different teams.

Instead of allowing teams to directly manage compute infrastructure, the Job Broker provides a centralized API that handles:

1. Job submission and validation.
2. Job lifecycle management.
3. GPU resource allocation.
4. Compute node selection and provisioning.
5. Priority-based scheduling.
6. Fair scheduling across teams.
7. Idle node detection and termination.
8. Job and node state persistence.
9. Infrastructure billing and cost reporting.

The application uses a simulated cloud provider to represent GPU node provisioning and termination.

SQLite is used to persist jobs, nodes, resource allocations, simulation state, and billing information.

---

## Key Features

### 1. Job Submission and Lifecycle Management

- Submit jobs through REST APIs.
- Validate job parameters.
- Support team-based job ownership.
- Support GPU requirements.
- Support estimated execution duration.
- Support job priorities.
- Implement idempotent job submission using an `Idempotency-Key`.
- Track job status throughout its lifecycle.
- Support job cancellation.

### 2. GPU-Aware Scheduling

- Schedule jobs according to GPU requirements.
- Reuse existing nodes when sufficient GPU capacity is available.
- Provision new nodes when existing capacity is insufficient.
- Select the smallest suitable node for a job.
- Prevent GPU over-allocation.
- Maintain team-based resource isolation.

### 3. Fake Cloud Provider

- Simulate GPU node provisioning.
- Simulate node startup time.
- Simulate node readiness.
- Simulate node termination.
- Avoid dependency on actual cloud infrastructure during development and testing.

### 4. Fair Scheduling

- Implement team-based round-robin scheduling.
- Support priority ordering within teams.
- Implement basic priority aging.
- Prevent one team from continuously monopolizing scheduling opportunities.

### 5. Idle Node Management

- Track node idle timestamps.
- Configure an idle timeout.
- Identify nodes that are no longer executing jobs.
- Terminate nodes after the configured idle period.
- Stop infrastructure billing when nodes are terminated.

### 6. Persistence and Restart Recovery

- Persist job information.
- Persist node information.
- Persist GPU allocation state.
- Persist simulation clock information.
- Persist billing history.
- Restore application state after restart.
- Reconstruct resource allocations from persisted running jobs.

### 7. Infrastructure Cost Tracking

- Track node billing duration.
- Support minimum billing duration.
- Calculate infrastructure costs using hourly node rates.
- Track running and idle infrastructure costs.
- Calculate GPU-hours.
- Generate team-based cost reports.
- Support cost filtering by team.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| FastAPI | REST API framework |
| SQLAlchemy | ORM and database operations |
| SQLite | Persistent database |
| Pydantic | Request and response validation |
| Uvicorn | ASGI application server |
| Pytest | Automated testing |
| HTTPX | API testing |
| Fake Provider | Simulated cloud infrastructure |

---

## Architecture

The application follows a layered architecture.

```text
                 Client / API Consumer
                          |
                          |
                          v
                  FastAPI Application
                          |
                          v
                    API Routers
                          |
             +------------+------------+
             |            |            |
             v            v            v
          Jobs API    Scheduler API  Costs API
             |            |            |
             +------------+------------+
                          |
                          v
                    Service Layer
                          |
        +-----------------+------------------+
        |                 |                  |
        v                 v                  v
    Job Service       Scheduler Service   Cost Tracker
        |                 |                  |
        |                 v                  |
        |             Fake Provider          |
        |                 |                  |
        |                 v                  |
        |              GPU Nodes             |
        |                                    |
        +----------------+-------------------+
                         |
                         v
                  SQLAlchemy ORM
                         |
                         v
                    SQLite DB
```

### Architecture Responsibilities

**API Layer**
- Handles incoming HTTP requests.
- Validates request data.
- Returns appropriate HTTP responses.
- Delegates business operations to service modules.

**Service Layer**
- Implements job management.
- Handles scheduling decisions.
- Manages GPU allocation.
- Controls node lifecycle.
- Tracks infrastructure costs.

**Fake Provider**
- Simulates infrastructure provisioning.
- Simulates node startup and termination.
- Provides a development environment without real cloud resources.

**Database Layer**
- Stores jobs and nodes.
- Maintains resource allocation information.
- Stores simulation state.
- Maintains billing records.

---

## Project Structure

```text
job-broker-test/
│
├── app/
│   ├── main.py
│   ├── config.py
│   │
│   ├── database/
│   │   └── database.py
│   │
│   ├── models/
│   │   ├── job.py
│   │   ├── node.py
│   │   └── ...
│   │
│   ├── schemas/
│   │   ├── job.py
│   │   └── ...
│   │
│   ├── routers/
│   │   ├── jobs.py
│   │   ├── scheduler.py
│   │   └── costs.py
│   │
│   ├── services/
│   │   ├── job_service.py
│   │   ├── scheduler.py
│   │   ├── idle_reaper.py
│   │   ├── simulation_service.py
│   │   ├── cost_tracker.py
│   │   └── ...
│   │
│   └── README.md
│
├── tests/
│   ├── test_jobs.py
│   ├── test_scheduler.py
│   ├── test_nodes.py
│   ├── test_costs.py
│   └── test_restart.py
│
├── requirements.txt
├── job_broker.db
└── README.md
```

*Note: The tree above describes the main application organization. Actual filenames may vary depending on the files present in your repository.*

---

## Requirements

Make sure the following software is installed:

- Python 3.10 or later
- pip
- Git

---

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/asprocoder/job-broker-test.git
cd job-broker-test
```

### 2. Create a Virtual Environment

```bash
python3 -m venv .venv
```

### 3. Activate the Virtual Environment

Linux / macOS:

```bash
source .venv/bin/activate
```

Windows:

```bash
.venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the Application

```bash
uvicorn app.main:app --reload
```

The application will start at:

```text
http://127.0.0.1:8000
```

---

## Environment Configuration

The application supports environment-based configuration.

| Variable | Description | Default |
|---|---|---|
| `DATABASE_URL` | Database connection URL | `sqlite:///./job_broker.db` |
| `IDLE_TIMEOUT_MINUTES` | Idle node termination timeout | `10` |
| `MAX_NODES` | Maximum number of nodes | `10` |
| `MIN_BILLING_MINUTES` | Minimum billing duration | `10` |

Example:

```bash
export DATABASE_URL="sqlite:///./job_broker.db"
export IDLE_TIMEOUT_MINUTES=10
export MAX_NODES=10
export MIN_BILLING_MINUTES=10
```

Configuration values can be adjusted according to the required simulation environment.

---

## Running the Application

Start the application:

```bash
uvicorn app.main:app --reload
```

Useful URLs:

| Resource | URL |
|---|---|
| Application | http://127.0.0.1:8000 |
| Swagger API Documentation | http://127.0.0.1:8000/docs |
| ReDoc Documentation | http://127.0.0.1:8000/redoc |

---

## API Documentation

The application exposes REST APIs through FastAPI.

Swagger UI provides an interactive interface to:

- Submit jobs.
- Retrieve job information.
- Cancel jobs.
- Trigger scheduling.
- Inspect cost reports.
- Test API request and response schemas.

Open:

```text
http://127.0.0.1:8000/docs
```

---

## API Endpoints

The following are the main endpoints used by the application.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Check application health |
| POST | `/api/jobs` | Submit a new job |
| GET | `/api/jobs` | Retrieve jobs |
| GET | `/api/jobs/{job_id}` | Retrieve a specific job |
| POST | `/api/jobs/{job_id}/cancel` | Cancel a job |
| POST | `/api/scheduler/run` | Trigger the scheduler |
| GET | `/api/costs` | Retrieve infrastructure cost report |
| GET | `/api/costs?team=vision` | Retrieve cost report for a team |

---

## Job Submission Example

Endpoint:

```http
POST /api/jobs
```

Headers:

```http
Content-Type: application/json
Idempotency-Key: vision-job-001
```

Request body:

```json
{
  "team": "vision",
  "gpus": 2,
  "estimated_minutes": 30,
  "priority": "high"
}
```

The API validates the request and creates a job.

The idempotency key prevents duplicate job creation when the same request is submitted again with the same key.

---

## Job Scheduling Workflow

The scheduler follows a GPU-aware allocation strategy.

1. A team submits a job.
2. The job is stored in SQLite.
3. The scheduler retrieves eligible queued jobs.
4. Scheduling fairness and priority rules determine which job is considered.
5. The scheduler checks whether an existing node belonging to the same team has sufficient available GPUs.
6. If a suitable node exists, the scheduler allocates available GPUs.
7. Otherwise, the scheduler provisions the smallest suitable node through the fake provider.
8. The node enters a startup state.
9. Once startup completes, the node becomes ready.
10. The job is assigned to the node and its execution state is tracked.
11. When the job finishes, the allocated GPU resources are released.

---

## Scheduling and Fairness

The scheduler supports multiple teams and uses fairness mechanisms to distribute scheduling opportunities.

### Team-Based Round-Robin

Teams receive scheduling opportunities in a round-robin manner.

This prevents a team with a large number of queued jobs from continuously occupying all available scheduling opportunities.

### Priority Ordering

Jobs can have different priority levels.

Higher-priority jobs are considered before lower-priority jobs within the applicable scheduling order.

### Priority Aging

Priority aging gradually improves the effective priority of waiting jobs.

This helps prevent lower-priority jobs from waiting indefinitely when higher-priority jobs continue to arrive.

---

## Node and GPU Management

Each compute node represents simulated GPU infrastructure.

The scheduler manages:

- Node ownership by team.
- Total GPU capacity.
- Available GPU capacity.
- Allocated GPUs.
- Node status.
- Node startup time.
- Node idle timestamps.
- Node termination time.

GPU allocation is checked before assigning a job to a node to prevent resource over-allocation.

Nodes are reused when possible to reduce unnecessary infrastructure provisioning.

---

## Idle Node Management

The idle reaper identifies nodes that are ready but no longer have running GPU workloads.

The process works as follows:

1. Identify ready nodes.
2. Check whether GPUs are currently allocated.
3. Determine how long each node has remained idle.
4. Compare the idle duration against the configured timeout.
5. Terminate nodes that exceed the timeout.
6. Finish the associated infrastructure billing period.
7. Persist the updated node state.

The idle timeout can be configured using:

```bash
export IDLE_TIMEOUT_MINUTES=10
```

---

## Persistence and Restart Recovery

The application uses SQLite to maintain state across application restarts.

Persisted information includes:

- Job records.
- Job execution statuses.
- Compute node records.
- GPU allocation state.
- Simulation clock state.
- Infrastructure billing records.

During application startup, the recovery process restores persisted information and reconstructs resource allocations using running jobs.

This prevents the application from losing its scheduling state when the FastAPI process restarts.

---

## Cost Tracking

The cost tracking module calculates infrastructure expenses independently of job execution time.

This is important because cloud infrastructure can continue generating costs even when a node is idle.

### Cost Calculation

The basic calculation is:

```text
Infrastructure Cost = Hourly Node Rate × Billed Hours
```

For example:

```text
Hourly Node Rate = $4.50
Actual Runtime   = 30 minutes

Infrastructure Cost = $4.50 × 0.5
                     = $2.25
```

### Minimum Billing Duration

The application supports a configurable minimum billing duration.

For example, if the minimum billing duration is 10 minutes and a node runs for only 5 minutes, the billable duration is 10 minutes.

### Cost Report

The cost reporting functionality provides:

- Total infrastructure cost.
- Running infrastructure cost.
- Idle infrastructure cost.
- GPU-hours.
- Billed hours.
- Team-based cost breakdown.

Retrieve all cost information:

```http
GET /api/costs
```

Retrieve cost information for a specific team:

```http
GET /api/costs?team=vision
```

---

## Testing

The project uses Pytest for automated testing.

Run all tests:

```bash
pytest -v
```

Run a specific test module:

```bash
pytest tests/test_jobs.py -v
```

```bash
pytest tests/test_scheduler.py -v
```

```bash
pytest tests/test_nodes.py -v
```

```bash
pytest tests/test_costs.py -v
```

```bash
pytest tests/test_restart.py -v
```

### Test Coverage

The tests should cover the following areas:

| Test Area | What to Verify |
|---|---|
| Job submission | Valid and invalid job requests |
| Idempotency | Duplicate requests do not create duplicate jobs |
| Job lifecycle | Job status transitions and cancellation |
| GPU allocation | Available GPU capacity and over-allocation prevention |
| Scheduler | Node selection and job assignment |
| Fairness | Round-robin scheduling between teams |
| Priority | Priority ordering and aging |
| Idle reaper | Termination of idle nodes |
| Restart recovery | Restoration of persisted state |
| Cost tracking | Billing duration and infrastructure cost calculations |

---

## Future Improvements

Possible future enhancements include:

- Integration with real cloud providers such as AWS, Azure, or GCP.
- Support for actual GPU execution workloads.
- Advanced scheduling algorithms.
- More sophisticated priority aging.
- Interruptible and preemptible compute nodes.
- Production-grade database migrations.
- Authentication and team-level authorization.
- Distributed scheduling.
- Advanced cost optimization.
- Monitoring and logging dashboards.
- Angular-based frontend dashboard.
- Trace replay and scheduling analytics.

---

## Conclusion

The Job Broker demonstrates a centralized approach to GPU-aware job scheduling and infrastructure management.

It combines job lifecycle management, GPU resource allocation, fair scheduling, simulated infrastructure provisioning, idle node cleanup, restart recovery, and infrastructure cost tracking into a modular FastAPI application.

The architecture provides a foundation that can be extended to support real cloud infrastructure and production-scale workload scheduling.