# SeatMatrix — API Design & Endpoints Reference

## 1. Conventions & Standards

- **Versioning:** All endpoints are prefixed with `/api/v1/`.
- **Tenant Resolution:** Resolved automatically from the HTTP `Host` subdomain (e.g., `Host: cinema1.localhost:8088`).
- **Interactive Docs:** OpenAPI 3.0 Swagger UI available at `/api/docs/swagger/`.
- **Payloads:** `application/json` for standard endpoints; `multipart/form-data` for image uploads (`cover_image`, `image`, `poster`).
- **Pagination:** Page-number pagination (`?page=1&page_size=20`).

## 2. Core Endpoints

### Authentication (`accounts`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/accounts/login/` | Public | Authenticate user and issue session/tokens |
| `POST` | `/api/v1/accounts/logout/` | Authenticated | Terminate active user session |
| `GET` | `/api/v1/accounts/check/auth` | Authenticated | Return current user profile & role flags (`is_tenant_manager`, `is_tenant_staff`) |

### Cinema Operations (`operations`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET, POST` | `/api/v1/operations/branches/` | Public (GET) / Manager (POST) | List branches or create branch with nested address |
| `GET, PATCH, DELETE` | `/api/v1/operations/branches/{id}/` | Manager / Branch Admin | Retrieve, update, or deactivate a branch |
| `GET, POST` | `/api/v1/operations/branches/{id}/halls/` | Public (GET) / Branch Admin+ (POST) | List halls in a branch or register a new hall |
| `POST` | `/api/v1/operations/seats/bulk-create/` | Branch Admin+ | Bulk-create row/seat grids with VIP flags |
| `GET, POST` | `/api/v1/operations/showtimes/` | Public (GET) / Branch Admin+ (POST) | List showtimes or schedule a new future showtime |

### Seat Reservation & Orders (`orders`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/orders/showtimes/{id}/seats/` | Public / Authenticated | Live seat map merging PostgreSQL `SOLD` state and Redis locks |
| `POST` | `/api/v1/orders/hold-seats/` | Authenticated | Acquire 10-minute Redis locks for 1 to 10 seats |
| `POST` | `/api/v1/orders/checkout/` | Authenticated | Validate optional coupon code and create a `PENDING` order |
| `GET` | `/api/v1/orders/` | Authenticated | List current customer's orders and issued tickets |

### Customer Profiles & Payments (`profiles`, `payments`)
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/profiles/customer/register/` | Public | Atomically create `User` and `Customer` profile |
| `GET` | `/api/v1/profiles/customer/profile/` | Customer (Self) | Retrieve customer profile and user details |
| `PATCH` | `/api/v1/profiles/customer/profile/edit/` | Customer (Self) | Update `firstname`, `last_name`, and `age` |
| `DELETE` | `/api/v1/profiles/customer/profile/delete/` | Customer (Self) | Delete customer account |
| `POST` | `/api/v1/payments/request/` | Authenticated | Initiate payment gateway flow for a `PENDING` order |

## 3. Sample Request & Response

### Hold Seats (`POST /api/v1/orders/hold-seats/`)

**Request:**
```json
{
  "showtime_id": 14,
  "showtime_seat_ids": [101, 102]
}
```

**Response (`200 OK`):**
```json
{
  "detail": "Seats reserved successfully.",
  "expires_in_seconds": 600,
  "held_seat_ids": [101, 102]
}
```