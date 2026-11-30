# 🎬 SeatMatrix — Multi-Tenant Cinema Seat Reservation Backend

**SeatMatrix** is a scalable, multi-tenant cinema management and online ticket reservation backend built with **Django 5.2**, **Django REST Framework**, and **`django-tenants`**. Each cinema operates in an isolated PostgreSQL schema while sharing a centralized user and movie catalog infrastructure.

---

## ✨ Key Features

- **Schema-Based Multi-Tenancy (`django-tenants`)**: Complete data isolation per cinema tenant via PostgreSQL schemas, routed dynamically by subdomain (e.g., `cinema1.lvh.me`).
- **Authentication & Role-Based Profiles**:
  - Custom `User` model supporting Email, Username, and Phone OTP login.
  - JWT authentication stored securely in `HttpOnly` cookies with refresh rotation.
  - Distinct role profiles: `Manager`, `Staff` (tenant-scoped), and `Customer`.
- **Real-Time Seat Locking (Redis)**: Prevents double-booking during checkout using TTL-based Redis locks, with seamless guest cart support (`X-Guest-Token`) and post-login cart claiming.
- **Cinema Operations**: Full hierarchy for Branches, Halls (`STANDARD`, `VIP`, `IMAX`, `3D`), Seat matrices, Showtimes, and live Showtime Seat maps.
- **Search & AI Recommendations**:
  - Full-text movie search powered by **Elasticsearch** with automatic database fallback and signal-based index syncing.
  - AI-powered movie recommendation assistant.
- **Promotions & Discounts**: Tenant-scoped `Coupon` codes (percentage, max cap, usage limit, validity window) and automatic weekday `DiscountRule`s.
- **Payments & Notifications**:
  - **ZarinPal** payment gateway integration with read-only financial audit logs (`Transaction`).
  - Asynchronous SMS (Kavenegar) and In-App notifications via **Celery & Redis**.
- **Tenant-Aware Django Admin**: Configured across all shared and tenant apps with `TenantAdminMixin`, query optimizations (`list_select_related`, `raw_id_fields`), and read-only audit controls.

---

## 🏗️ Architecture (Shared vs. Tenant Schemas)

| Scope | Schema | Django Apps |
|---|---|---|
| **Shared** | `public` | `accounts`, `cinemas`, `profiles` |
| **Tenant** | `<cinema_schema>` | `operations`, `orders`, `payments`, `promotions`, `notifications` |

---

## 🛠️ Tech Stack

- **Backend**: Python 3.11, Django 5.2, Django REST Framework, SimpleJWT
- **Multi-Tenancy & DB**: `django-tenants`, PostgreSQL
- **Async & Caching**: Celery, Redis
- **Search**: Elasticsearch
- **DevOps & Quality**: Docker, Docker Compose, Black, Flake8, Pytest

---

## 📂 Project Structure

```text
SeatMatrix/
└── src/
    ├── accounts/        # Custom User, JWT Cookie Auth, OTP
    ├── cinemas/         # Tenant (Cinema), Domains, Shared Movies, ES Search, AI Assistant
    ├── core/            # Settings, URLs, Celery config, WSGI/ASGI
    ├── notifications/   # SMSLog, InAppNotification, Celery tasks
    ├── operations/      # Branches, Halls, Seats, Showtimes, ShowtimeSeats
    ├── orders/          # Orders, Tickets, Redis Seat Locking, Guest Cart
    ├── payments/        # ZarinPal Gateway & Transaction Audit Logs
    ├── profiles/        # Manager, Staff, Customer profiles
    ├── promotions/      # Coupons & Automatic Discount Rules
    ├── Dockerfile
    ├── docker-compose.yml
    ├── pyproject.toml
    └── .flake8
```

---

## 🚀 Getting Started (Docker)

### 1. Clone the repository
```bash
git clone [https://github.com/mahdi-nabikhan/SeatMatrix.git](https://github.com/mahdi-nabikhan/SeatMatrix.git)
cd SeatMatrix/src
```

### 2. Configure Environment Variables
Create a `.env` file in `src/` (based on your local/staging settings):
```env
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,.lvh.me

DB_NAME=seatmatrix
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=db
DB_PORT=5432

REDIS_URL=redis://redis:6379/0
ELASTICSEARCH_URL=http://elasticsearch:9200
ZARINPAL_MERCHANT_ID=your-merchant-id
AI_API_KEY=your-ai-api-key
```

### 3. Build and Run Containers
```bash
docker compose up --build -d
```

### 4. Run Migrations (Shared & Tenant)
```bash
docker compose exec web python manage.py migrate_schemas
```

### 5. Create a Superuser (Public Schema)
```bash
docker compose exec web python manage.py createsuperuser
```

---

## 🌐 Multi-Tenant Local Development

Use **`lvh.me`** (which resolves `*.lvh.me` to `127.0.0.1`) to test subdomain routing locally:

- **Public / Shared Admin**: `http://lvh.me:8000/admin/`
- **Tenant Example**: `http://cinema1.lvh.me:8000/api/v1/`

---

## 🧪 Testing & Code Quality

The test suite includes **60 automated tests** covering multi-tenant schema isolation, JWT/OTP auth, Redis seat locking, ZarinPal payments, promotions, and notifications.

```bash
# Run full test suite
docker compose exec web pytest --reuse-db

# Run tests with coverage report
docker compose exec web pytest --reuse-db --cov=. --cov-report=term-missing

# Format & lint code
docker compose exec web black .
docker compose exec web flake8 .
```

---

## 🗺️ Roadmap

- [x] Core Multi-Tenant Backend & All Domain Apps
- [x] Redis Seat Locking, ZarinPal Integration & Celery Notifications
- [x] Comprehensive Test Suite (60/60 Passing) & Code Quality (Black/Flake8)
- [x] Django Admin Panel (Shared & Tenant-Scoped)
- [x] Interactive API Documentation (OpenAPI / Swagger via `drf-spectacular`)
- [ ] Next.js Frontend Integration
- [ ] Production Deployment (`gunicorn` + `docker-compose.prod.yml` + CI/CD)