# Event-Driven Lending Order System

## 1. Project Overview

The project redesigns the order processing system of a
micro-lending startup serving small shop owners.

The system replaces synchronous order processing with
an event-driven architecture using independent workers.

## 2. Objectives

- Implement asynchronous order processing.
- Improve system reliability and scalability.
- Support independent event workers.
- Handle failed messages using automatic retries.
- Recover unprocessed events after worker crashes.
- Retain data for at least seven years.
- Compare synchronous and event-driven performance.

## 3. Technology Stack

- Python 3.11
- FastAPI
- MySQL 8.0
- SQLAlchemy
- PyMySQL
- Pytest
- Locust
- Git and GitHub

## 4. Architecture Diagram

```mermaid
flowchart TD
    A[Client] --> B[FastAPI REST API]
    B --> C[(MySQL Database)]
    B --> D[(Persistent Event Queue)]
    D --> E[Order Worker]
    E -->|ORDER_CREATED| D
    D --> F[Payment Worker]
    F -->|ORDER_PAID| D
    D --> G[Fulfillment Worker]
    G -->|ORDER_FULFILLED| D
    E --> C
    F --> C
    G --> C
    E --> H[Retry Mechanism]
    F --> H
    G --> H
    H -->|Retry| D
    H -->|Retry Limit Exceeded| I[Dead Letter Queue]
```

The event queue and dead-letter queue are implemented
using persistent MySQL tables.

## 5. Order Lifecycle

PENDING -> CREATED -> PAID -> FULFILLED

Each stage is handled by an independent worker.
Successful processing generates the next event.

Payment and fulfillment operations are simulated
for this demonstration.

## 6. Event Schema

Each event contains:

| Field | Description |
|---|---|
| event_id | Unique event identifier |
| event_type | Type of event |
| order_id | Associated order identifier |
| payload | JSON event data |
| status | Current processing status |
| attempts | Number of processing attempts |
| created_at | Event creation timestamp |
| available_at | Next available processing time |
| locked_until | Worker lease expiration time |
| processed_at | Successful processing timestamp |
| last_error | Latest processing error |

Supported event types:

- ORDER_REQUESTED
- ORDER_CREATED
- ORDER_PAID
- ORDER_FULFILLED

## 7. Database Design

### Orders Table

Stores order details, customer information, amount,
order status, timestamps and soft-delete information.

### Events Table

Stores persistent events, processing status,
retry attempts and worker lease information.

### Dead Letter Queue

Retains messages that exceed the maximum retry limit,
along with their failure details.

## 8. Retry Mechanism

Failed events are automatically retried.

Maximum processing attempts: 3

Exponential backoff:

- First retry: 2 seconds
- Second retry: 4 seconds

After the third failed attempt, the event is marked
as dead-lettered and retained for investigation.

## 9. Worker Crash Recovery

Workers claim events using database row locking
and a time-limited processing lease.

If a worker crashes before completing an event,
the event becomes available after its lease expires.

Order updates, event completion and next-event
creation are committed in a single transaction.

Idempotency checks prevent duplicate processing.

## 10. Data Retention Policy

- Physical deletion is not supported.
- Deleted orders are marked using deleted_at.
- Soft-deleted orders can be restored.
- Orders and event records are retained indefinitely,
  satisfying the minimum seven-year retention period
  at the application level.
- Production deployment requires database backups,
  access controls and retention monitoring.

## 11. Architectural Trade-offs

| Decision | Advantage | Limitation |
|---|---|---|
| Event-driven processing | Independent processing | Eventual consistency |
| MySQL-backed queue | Simple setup and persistence | Database polling overhead |
| Independent workers | Failure isolation | Additional coordination |
| Automatic retries | Improved reliability | Increased processing time |
| Soft deletes | Data retention and restoration | Increased storage usage |

MySQL is selected instead of RabbitMQ to reduce
infrastructure requirements for the local prototype.

A dedicated message broker may be preferable
for larger production workloads.

## 12. Performance Testing

Two implementations will be compared:

### Before: Synchronous Architecture

Order creation, payment and fulfillment are processed
within a single API request.

### After: Event-Driven Architecture

The API accepts the order and independent workers
process the remaining operations asynchronously.

Performance metrics:

- Average API response time
- 95th percentile response time
- Requests per second
- Error rate
- End-to-end order completion time

Both implementations will use equivalent workloads.

Actual performance results will be recorded after
conducting load tests using Locust.

## 13. Testing Strategy

- Order lifecycle testing
- Event validation testing
- Duplicate-event prevention testing
- Retry mechanism testing
- Poison-message handling testing
- Worker crash recovery testing
- Soft-delete and restore testing
- Performance testing

## 14. Expected Outcome

A reliable event-driven order processing system
with independent workers, automatic failure recovery,
persistent event storage and measurable performance.