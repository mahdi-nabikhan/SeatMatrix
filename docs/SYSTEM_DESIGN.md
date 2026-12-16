# SeatMatrix — System Design & Concurrency Flows

This document describes the core runtime workflows, concurrency handling, and scalability design of SeatMatrix.

## 1. Real-Time Seat Reservation Pipeline

Popular screenings create burst contention on specific seats. SeatMatrix prevents double-booking by combining **Redis atomic locks** for temporary holds with **PostgreSQL ACID transactions** for finalized ticket sales.

```mermaid
sequenceDiagram
    participant C as Customer
    participant API as Django API
    participant R as Redis Lock Store
    participant DB as PostgreSQL
    participant B as Celery Beat / Worker

    C->>API: POST /api/v1/orders/hold-seats/
    API->>DB: Verify ShowtimeSeats are not SOLD
    API->>R: SET lock:showtime:{id}:seat:{id} user_id NX EX 600
    R-->>API: Lock Acquired (10-min TTL)
    API-->>C: 200 OK (Status: RESERVED_BY_ME)

    C->>API: POST /api/v1/orders/checkout/
    API->>DB: Atomic transaction: Create PENDING Order & Tickets
    API-->>C: Payment Gateway Redirect URL

    alt Payment Succeeds
        C->>API: Payment Callback
        API->>DB: Atomic transaction: Order -> PAID, ShowtimeSeats -> SOLD
        API->>R: Release temporary Redis locks
    else Payment Abandoned / Timeout
        R-->>R: Redis TTL expires automatically (seats become AVAILABLE)
        B->>DB: Periodic job cancels expired PENDING orders
    end
```

### Seat State Machine
- **`AVAILABLE`:** Not `SOLD` in PostgreSQL and no active lock key in Redis.
- **`RESERVED`:** Active Redis lock held by another user (`TTL` remaining).
- **`RESERVED_BY_ME`:** Active Redis lock owned by the requesting user (`lock_value == user.id`).
- **`SOLD`:** Permanently committed in PostgreSQL upon verified payment.

## 2. Asynchronous & Scheduled Processing

- **Celery Beat:** Triggers periodic cleanup tasks to cancel abandoned `PENDING` orders whose reservation windows have elapsed.
- **Celery Worker:** Processes background tasks decoupled from synchronous HTTP response latency.

## 3. Stateless Application & Media Architecture

- Application containers (`web`, `celery_worker`, `celery_beat`) hold no local file state.
- All branch covers, hall photos, movie posters, and gallery uploads stream directly to **MinIO** (`cinema-media` bucket) via `django-storages`, enabling horizontal scaling of Django workers behind a load balancer.