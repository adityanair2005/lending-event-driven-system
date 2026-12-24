# Performance Benchmark Report

## 1. Objective

Evaluate the performance of synchronous order processing against an event-driven asynchronous architecture for a micro-lending startup.

## 2. Testing Environment

- Operating System: Windows 11
- Python: 3.11.9
- Database: MySQL 8.0.44
- Backend: FastAPI
- Load Testing Tool: Locust 2.48.0
- Independent Workers: Order, Payment and Fulfillment
- Concurrent Users: 10
- Configured Test Duration: 30 seconds
- Spawn Rate: 2 users per second

## 3. Load Testing Results

| Metric | Before (Sync) | After (Async) |
|---|---:|---:|
| Total Requests | 187 | 260 |
| Average Response Time | 404 ms | 36 ms |
| Median Response Time | 340 ms | 27 ms |
| Minimum Response Time | 320 ms | 9 ms |
| Maximum Response Time | 1879 ms | 249 ms |
| P95 Latency | 970 ms | 100 ms |
| P99 Latency | 1879 ms | 230 ms |
| Requests per Second | 6.66 | 9.15 |
| Failure Rate | 0% | 0% |

## 4. Performance Improvements

- Average API response time reduced by 91.09%.
- API responses were approximately 11.22 times faster.
- Request throughput increased by 37.39%.
- P95 latency reduced by 89.69%.
- All 447 benchmark orders were successfully fulfilled.

## 5. End-to-End Fulfillment

A separate sequential test was conducted using 10 orders per processing mode.

| Metric | Synchronous | Asynchronous |
|---|---:|---:|
| Average Completion | 327.19 ms | 1005.19 ms |
| Median Completion | 324.97 ms | 949.43 ms |
| Minimum Completion | 321.31 ms | 917.43 ms |
| Maximum Completion | 339.21 ms | 1188.03 ms |
| Successful Orders | 10/10 | 10/10 |

## 6. Reliability Testing

- All 25 automated tests passed.
- Automatic retries with exponential backoff verified.
- Poison messages successfully transferred to the dead-letter queue.
- Worker crash recovery successfully demonstrated.
- Soft deletion and restoration verified.
- No benchmark request failures observed.

## 7. Architectural Trade-offs and Limitations

The asynchronous architecture reduces API response latency by accepting orders before their processing is completed. Independent workers subsequently process the order lifecycle.

Complete asynchronous fulfillment takes longer in the sequential test because of database transactions, worker polling, event scheduling and client-side status polling.

The synchronous and asynchronous endpoints perform equivalent simulated business stages but have different event-processing and persistence overheads.

These results represent a local development environment and a limited workload, rather than production-scale capacity.

## 8. Conclusion

The event-driven architecture significantly improves API responsiveness and request throughput while providing independent processing, retry mechanisms and crash recovery.

Although end-to-end fulfillment takes longer under the sequential test, the architecture provides a stronger foundation for scalable and resilient order processing.

## 9. Supporting Evidence

- before.html
- before_stats.csv
- after.html
- after_stats.csv
- completion_results.json
- Automated test report
- Worker crash recovery screenshot