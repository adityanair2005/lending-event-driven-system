# LendFlow – Event-Driven Lending Order System

## Project Overview

LendFlow is an event-driven lending order management system
designed for a micro-lending startup serving small shop owners.

The system processes orders through independent workers,
providing asynchronous processing, automatic retries,
poison-message handling and worker crash recovery.

## Features

- Interactive React dashboard
- Synchronous and asynchronous order processing
- Independent order, payment and fulfillment workers
- Persistent MySQL event queue
- Automatic retries with exponential backoff
- Dead-letter queue
- Worker crash recovery
- Duplicate-event prevention
- Event history and lifecycle tracking
- Soft deletion and restoration
- Seven-year application-level data retention policy
- REST API with Swagger documentation
- Performance analytics dashboard

## Technology Stack

- Python 3.11
- FastAPI
- MySQL 8.0
- SQLAlchemy
- React.js
- Vite
- Recharts
- Pytest
- Locust
- Git and GitHub

## System Architecture

```mermaid
flowchart TD
    A[React Dashboard] --> B[FastAPI]
    B --> C[(MySQL Orders)]
    B --> D[(Persistent Event Queue)]
    D --> E[Order Worker]
    E -->|ORDER_CREATED| D
    D --> F[Payment Worker]
    F -->|ORDER_PAID| D
    D --> G[Fulfillment Worker]
    G --> H[Order Fulfilled]
    E --> C
    F --> C
    G --> C
    D --> I[Retry Mechanism]
    I --> D
    I -->|Maximum Attempts| J[Dead Letter Queue]
```

## Order Lifecycle

PENDING → CREATED → PAID → FULFILLED

## Project Structure

```text
lending-event-driven-system/
├── app/
├── workers/
├── tests/
├── benchmarks/
├── docs/
├── frontend/
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation

Create and activate the Python virtual environment:

```powershell
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a MySQL database named `lending_db`.

Create a `.env` file in the project root:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=YOUR_PASSWORD
DB_NAME=lending_db
```

Initialize database tables:

```powershell
python -c "from app.database import Base, engine; import app.models; Base.metadata.create_all(bind=engine)"
```

## Running the Application

Start the backend:

```powershell
uvicorn app.main:app --reload --port 8020
```

Start each worker in a separate terminal with the Python
virtual environment activated:

```powershell
python -m workers.worker order
```

```powershell
python -m workers.worker payment
```

```powershell
python -m workers.worker fulfillment
```

Start the frontend in another terminal:

```powershell
cd frontend
npm install
npm run dev
```

## Application URLs

- Frontend: http://localhost:5173
- Backend: http://127.0.0.1:8020
- Swagger: http://127.0.0.1:8020/docs

## Performance Results

| Metric | Synchronous | Asynchronous |
|---|---:|---:|
| Total Requests | 187 | 260 |
| Average API Response | 404 ms | 36 ms |
| Median Response | 340 ms | 27 ms |
| P95 Latency | 970 ms | 100 ms |
| Requests per Second | 6.66 | 9.15 |
| Failure Rate | 0% | 0% |

### Key Results

- 91.09% reduction in average API response time.
- 11.22 times faster API response.
- 37.39% increase in request throughput.
- All 447 benchmark orders successfully fulfilled.

### End-to-End Fulfillment

| Metric | Synchronous | Asynchronous |
|---|---:|---:|
| Average Completion | 327.19 ms | 1005.19 ms |
| Successful Orders | 10/10 | 10/10 |

Asynchronous processing improves API responsiveness
but introduces additional end-to-end latency due to
queue processing and polling.

## Automated Testing

```powershell
python -m pytest tests/test_system.py -v
```

Last recorded results:

- Total tests: 25
- Passed: 25
- Failed: 0
- Warnings: 1
- Execution time: 4.72 seconds

## Worker Crash Recovery

Stop the currently running order worker and start:

```powershell
python -m workers.worker order --crash
```

Create an asynchronous order to trigger the crash.

Wait for the 10-second processing lease to expire
and restart the normal order worker:

```powershell
python -m workers.worker order
```

The expired event is automatically recovered and processed.

## Data Retention

Orders are soft deleted using a deleted_at timestamp.
Deleted records remain in the database and can be restored.

The application retains records indefinitely to support
the minimum seven-year retention requirement.

Production deployment requires additional access controls,
database backups and retention enforcement.

## Documentation

- Design Document: docs/DESIGN.md
- Performance Report: benchmarks/PERFORMANCE_REPORT.md
- Baseline Load Test: benchmarks/before.html
- Event-Driven Load Test: benchmarks/after.html
- Completion Results: benchmarks/completion_results.json

## Limitations

This is a local development prototype with simulated
payment and fulfillment operations. Authentication,
production deployment and real payment integrations
are outside the current implementation.

## Developer

Aditya Nair

Enrollment Number: 23BT04078

B.Tech Computer Science and Engineering

GSFC University

Stage 3 – System Design & Performance