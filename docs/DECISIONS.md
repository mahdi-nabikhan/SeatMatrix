# SeatMatrix — Architectural Decision Records (ADRs)

This file documents key technical choices made during the design of SeatMatrix, including considered alternatives and trade-offs.

---

## ADR-001: Schema-per-Tenant Multi-Tenancy (`django-tenants`)

- **Status:** Accepted
- **Context:** Multiple cinema brands operate on the same platform, each with its own branches, halls, movies, showtimes, staff, and financial orders.
- **Options Considered:**
  1. Shared database & shared tables with a `tenant_id` foreign key on every model.
  2. Separate database instances per tenant.
  3. **Schema-per-tenant in a single PostgreSQL cluster (`django-tenants`).**
- **Decision:** Chose **Schema-per-tenant**.
- **Rationale & Trade-offs:**
  - *Pros:* Strong logical isolation at the PostgreSQL schema level; eliminates cross-tenant data leaks caused by a forgotten `.filter(tenant=...)`; simplifies per-tenant backup and archival.
  - *Cons:* Requires running `migrate_schemas` across all tenant schemas during schema updates.

---

## ADR-002: Redis Distributed Locks (`SET NX EX`) for Seat Holding

- **Status:** Accepted
- **Context:** Users need ~10 minutes to select seats, apply discount coupons, and complete external payment gateway checkout without losing their chosen seats.
- **Options Considered:**
  1. PostgreSQL row-level locks (`SELECT FOR UPDATE`).
  2. Database status column (`RESERVED` with `reserved_until` timestamp).
  3. **Redis atomic keys with automatic TTL (`SET NX EX`).**
- **Decision:** Chose **Redis atomic locks** merged dynamically with PostgreSQL `SOLD` state on read.
- **Rationale & Trade-offs:**
  - *Pros:* Sub-millisecond atomic lock acquisition under high concurrency; automatic lock expiration via TTL without database write amplification or cron-dependent seat release.
  - *Cons:* Live seat-map reads merge Postgres and Redis state in memory per showtime.

---

## ADR-003: MinIO (S3-Compatible Storage) over Local Filesystem

- **Status:** Accepted
- **Context:** Branches, halls, and movies support cover images and multi-image galleries uploaded via multipart API requests.
- **Decision:** Chose **MinIO** integrated through `django-storages` and `boto3`.
- **Rationale & Trade-offs:**
  - *Pros:* Keeps Django containers stateless; prevents shared-volume permission issues across containers; 100% API-compatible with AWS S3 and managed object storage providers in production.
  - *Cons:* Requires bucket initialization (`minio-init`) and endpoint routing configuration in Docker Compose.

---

## ADR-004: Celery + Redis for Background & Periodic Tasks

- **Status:** Accepted
- **Context:** Unpaid orders must expire reliably and background jobs must not block API threads.
- **Decision:** Chose **Celery Worker + Celery Beat** backed by Redis.
- **Rationale:** Reuses existing Redis infrastructure as the message broker while providing reliable retry semantics and cron-like periodic scheduling.

---

## ADR-005: Elasticsearch for Catalog Search

- **Status:** Accepted
- **Context:** Users search across movie titles, genres, and descriptions.
- **Decision:** Integrated **Elasticsearch** alongside PostgreSQL.
- **Rationale:** Offloads full-text search queries from the primary transactional PostgreSQL database and supports relevance scoring and fuzzy matching.