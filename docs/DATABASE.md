# SeatMatrix — Database Architecture & Data Modeling

SeatMatrix runs on **PostgreSQL 15** using a dual-tier schema topology managed by `django-tenants`.

## 1. Schema Isolation Topology

| Schema Tier | Apps Included | Responsibility |
| :--- | :--- | :--- |
| **`public` (Shared)** | `customers` (`Tenant`, `Domain`), `accounts` (`User`) | Global user authentication credentials and subdomain-to-schema routing table. |
| **`<tenant_schema>` (Isolated)** | `cinemas`, `operations`, `orders`, `payments`, `profiles` | Tenant-scoped branches, halls, seats, movies, showtimes, staff, customers, orders, and tickets. |

## 2. Entity-Relationship Diagram (Tenant Scope)

```mermaid
erDiagram
    CinemaBranch ||--|| Address : "has physical"
    CinemaBranch ||--o{ CinemaBranchImage : "has gallery (max 10)"
    CinemaBranch ||--o{ Hall : "contains"
    CinemaBranch }o--o{ Staff : "managed by (branch_admins)"

    Hall ||--o{ HallImage : "has gallery (max 10)"
    Hall ||--o{ Seat : "configured with"
    Hall ||--o{ Showtime : "hosts"

    Movie ||--o{ MovieImage : "has gallery"
    Movie ||--o{ Showtime : "screened in"

    Showtime ||--o{ ShowtimeSeat : "generates availability"
    Seat ||--o{ ShowtimeSeat : "mapped to"

    Customer ||--o{ Order : "places"
    Order ||--o{ Ticket : "contains"
    ShowtimeSeat ||--o| Ticket : "issued for"
```

## 3. Data Integrity & Query Optimization

- **Atomic Multi-Model Writes:** Operations spanning multiple tables (`CinemaBranch + Address`, `Customer + User`, `Staff + User`, `Order + Tickets`) execute inside `@transaction.atomic` blocks to guarantee consistency.
- **Bulk Inserts (`bulk_create`):**
  - `SeatBulkCreateSerializer` generates entire row/column seating grids (`A1..C20`) in a single SQL `INSERT` with `ignore_conflicts=True`.
  - `ShowtimeCreateSerializer` bulk-initializes `AVAILABLE` `ShowtimeSeat` records for every seat in the target hall upon showtime creation.
- **Domain Constraints:** Serializers enforce hall seating capacity caps, future-only showtime timestamps, active movie/hall checks, and a 10-image limit per branch/hall gallery.