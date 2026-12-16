# SeatMatrix — Security Architecture

SeatMatrix enforces defense-in-depth across tenant boundaries, role permissions, concurrency controls, and file uploads.

## 1. Multi-Tenant Data Isolation

- Every request passes through `TenantMainMiddleware`, binding the database connection's PostgreSQL `search_path` strictly to the resolved subdomain's schema.
- Tenant operational tables (`branches`, `halls`, `showtimes`, `orders`, `staff`) reside inside isolated schemas, preventing cross-tenant reads or writes even if a query omits explicit tenant filters.

## 2. Role-Based & Object-Level Access Control (RBAC)

Permissions are enforced at both the API view layer and serializer/object level:

| Role | Identification | Allowed Scope |
| :--- | :--- | :--- |
| **Tenant Manager** | `is_tenant_manager(user, tenant)` | Full management over all branches, halls, movies, showtimes, promotions, and staff within the active tenant. |
| **Branch Admin** | `is_tenant_staff(user, tenant)` + `_is_branch_admin` | Write access (`POST`, `PATCH`, `DELETE`) restricted strictly to branches where `branch.branch_admins.filter(user=user, is_active=True)` is true. |
| **Customer** | Authenticated `User` with `Customer` profile | Read access to active catalog/showtimes and write access scoped strictly to their own orders, seat holds, and profile. |

## 3. Concurrency & Abuse Controls

- **Anti-Hoarding Limits:** `HoldSeatsInputSerializer` restricts seat holds to between `1` and `10` unique `showtime_seat_ids` per request (`sorted(set(value))`), preventing malicious actors from locking an entire auditorium.
- **Lock Ownership Verification:** During checkout, the backend verifies that each requested seat's Redis lock belongs to `request.user.id` before creating an order.
- **Temporal & State Validation:** Showtime creation and updates reject timestamps in the past (`start_time <= timezone.now()`) as well as inactive halls or movies.

## 4. Media Upload & Storage Hardening

- Uploaded images are routed through `django-storages` directly to MinIO object storage (`cinema-media`), keeping application containers free of user-uploaded executable paths.
- Gallery serializers enforce a strict cap of **10 images per branch and per hall** to prevent storage exhaustion.