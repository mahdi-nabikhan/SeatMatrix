# SeatMatrix — High-Level Architecture

**SeatMatrix** is a multi-tenant cinema management and real-time ticket booking platform built with Django, Django REST Framework, PostgreSQL, Redis, Celery, MinIO, and Elasticsearch.

## System Topology

```mermaid
flowchart TB
    Client["Client (React SPA / API Consumer)"]

    subgraph App["Django Application Layer"]
        MW["TenantMainMiddleware (Subdomain Routing)"]
        DRF["Django REST Framework (/api/v1/)"]
        Perm["RBAC & Object-Level Permissions"]
    end

    subgraph Infra["Data, Cache & Storage Layer"]
        PG[("PostgreSQL 15\n(Shared + Tenant Schemas)")]
        Redis[("Redis 7\n(Distributed Locks & Broker)")]
        MinIO[("MinIO S3 Storage\n(cinema-media)")]
        ES[("Elasticsearch 8\n(Movie Catalog Search)")]
    end

    subgraph Async["Background Workers"]
        CW["Celery Worker"]
        CB["Celery Beat"]
    end

    Client -->|"Host: cinema1.domain.com"| MW
    MW --> DRF
    DRF --> Perm
    Perm --> PG
    Perm --> Redis
    Perm --> MinIO
    Perm --> ES
    CB --> Redis
    Redis --> CW
    CW --> PG
```

## Architectural Layers

1. **Tenant Routing Layer:** `TenantMainMiddleware` inspects the incoming `Host` header subdomain and switches PostgreSQL's `search_path` to the corresponding tenant schema before any view logic executes.
2. **API & Business Logic Layer:** Versioned REST endpoints (`/api/v1/`) separated by domain (`accounts`, `operations`, `orders`, `profiles`, `payments`).
3. **Persistence & State Layer:** PostgreSQL stores durable relational records, while Redis manages high-throughput ephemeral seat locks and message brokering.
4. **Media & Search Layer:** MinIO provides S3-compatible object storage for images, and Elasticsearch indexes movie metadata for fast search.
5. **Asynchronous Execution Layer:** Celery Worker and Celery Beat execute scheduled cleanup jobs and background tasks outside the HTTP request lifecycle.

## Detailed Documentation Index

- **System Design & Concurrency:** [SYSTEM_DESIGN.md](./SYSTEM_DESIGN.md)
- **Technical Decisions (ADRs):** [DECISIONS.md](./DECISIONS.md)
- **Database Schema & ERD:** [DATABASE.md](./DATABASE.md)
- **API Reference:** [API.md](./API.md)
- **Security Architecture:** [SECURITY.md](./SECURITY.md)