# 🎬 SeatMatrix — Multi-Tenant Cinema Seat Reservation Backend

**SeatMatrix** is a scalable, multi-tenant cinema management and online ticket reservation backend built with **Django 5.2**, **Django REST Framework**, and **`django-tenants`**. Each cinema operates in an isolated PostgreSQL schema while sharing centralized user authentication and movie catalog infrastructure.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![DRF](https://img.shields.io/badge/DRF-REST_API-A30000)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![MinIO](https://img.shields.io/badge/MinIO-S3_Storage-C72E49?logo=minio&logoColor=white)
![Elasticsearch](https://img.shields.io/badge/Elasticsearch-8-005571?logo=elasticsearch&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

---

## 🎥 End-to-End Demo (User Booking Flow)

<!-- Drag and drop your 30–50s .mp4 screen recording directly here in GitHub's README editor -->
> **Full Walkthrough (~45s):** User Login → Browsing Cinemas & Branches → Selecting Movie & Showtime → Real-Time Seat Map & Redis Seat Hold → Coupon & Checkout → Viewing Issued Tickets in Customer Profile (`/profile`).

*(Drop your `.mp4` recording here in GitHub's web editor to embed the native video player.)*

---

## ✨ Key Features

- **Schema-Based Multi-Tenancy (`django-tenants`)**: Complete data isolation per cinema tenant via PostgreSQL schemas, routed dynamically by subdomain (e.g., `cinema1.lvh.me`).
- **Authentication & Role-Based Profiles**:
  - Custom `User` model supporting Email, Username, and Phone OTP login.
  - JWT authentication stored securely in `HttpOnly` cookies with refresh token rotation.
  - Distinct role profiles: `Manager`, `Staff` (branch-scoped), and `Customer`.
- **Real-Time Seat Locking (Redis)**: Prevents double-booking during checkout using TTL-based Redis atomic locks (`AVAILABLE` → `RESERVED` / `RESERVED_BY_ME` → `SOLD`), with guest cart support (`X-Guest-Token`) and post-login cart claiming.
- **Cinema Operations**: Full hierarchy for Branches, Halls (`STANDARD`, `VIP`, `IMAX`, `3D`), bulk Seat matrices, Showtimes, and live Showtime Seat maps.
- **S3-Compatible Object Storage (MinIO)**: Media assets (branch cover images, hall photos, movie posters, and galleries) stored in MinIO via `django-storages` with automated `cinema-media` bucket initialization in Docker Compose.
- **Search & AI Recommendations**:
  - Full-text movie search powered by **Elasticsearch** with automatic database fallback and signal-based index syncing.
  - AI-powered movie recommendation assistant.
- **Promotions & Discounts**: Tenant-scoped `Coupon` codes (percentage, max cap, usage limit, validity window) and automatic weekday `DiscountRule`s.
- **Payments & Notifications**:
  - **ZarinPal** payment gateway integration with read-only financial audit logs (`Transaction`).
  - Asynchronous SMS (Kavenegar) and In-App notifications via **Celery & Redis**.
- **Tenant-Aware Django Admin & OpenAPI Docs**: Configured across shared and tenant apps with `TenantAdminMixin`, query optimizations, and interactive Swagger UI at `/api/docs/swagger/`.

---

## 🏗️ Architecture (Shared vs. Tenant Schemas)

| Scope | Schema | Django Apps |
|---|---|---|
| **Shared** | `public` | `accounts`, `cinemas`, `profiles` |
| **Tenant** | `<cinema_schema>` | `operations`, `orders`, `payments`, `promotions`, `notifications` |

### 📚 Technical Documentation

For deep-dive architectural specs and design decisions, see the [`docs/`](./docs/) directory:

- [High-Level Architecture](./docs/ARCHITECTURE.md)
- [System Design & Concurrency Flows](./docs/SYSTEM_DESIGN.md)
- [Architectural Decision Records (ADRs)](./docs/DECISIONS.md)
- [Database Schema & ERD](./docs/DATABASE.md)
- [API Design & Endpoints Reference](./docs/API.md)
- [Security Architecture](./docs/SECURITY.md)

---

## 🛠️ Tech Stack

- **Backend**: Python 3.11, Django 5.2, Django REST Framework, SimpleJWT
- **Multi-Tenancy & DB**: `django-tenants`, PostgreSQL 15
- **Async, Cache & Locking**: Celery (Worker & Beat), Redis 7
- **Object Storage & Search**: MinIO (`django-storages` / `boto3`), Elasticsearch 8
- **DevOps & Quality**: Docker, Docker Compose, Black, Flake8, Pytest

---

## 📂 Project Structure

```text
SeatMatrix/
├── docs/                # Architecture, System Design, ADRs, DB, API & Security docs
└── src/
    ├── accounts/        # Custom User, JWT HttpOnly Cookie Auth, OTP
    ├── cinemas/         # Tenant (Cinema), Domains, Shared Movies, ES Search, AI Assistant
    ├── core/            # Settings, URLs, Celery config, WSGI/ASGI
    ├── notifications/   # SMSLog (Kavenegar), InAppNotification, Celery tasks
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
Create a `.env` file in `src/`:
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

AWS_ACCESS_KEY_ID=minioadmin
AWS_SECRET_ACCESS_KEY=minioadmin123
AWS_STORAGE_BUCKET_NAME=cinema-media
AWS_S3_ENDPOINT_URL=http://minio:9000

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

## 🌐 Multi-Tenant Local Development & Service Ports

Use **`lvh.me`** (which resolves `*.lvh.me` to `127.0.0.1`) to test subdomain routing locally:

- **Backend API & Swagger Docs**: `http://cinema1.lvh.me:8088/api/docs/swagger/`
- **Public / Shared Admin**: `http://lvh.me:8088/admin/`
- **MinIO Console**: `http://localhost:9001` (Bucket: `cinema-media`)
- **Frontend SPA**: [SeatMatrix Frontend (React + TypeScript + Vite)](https://github.com/mahdi-nabikhan/SeatMatrix-frontend)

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
- [x] S3-Compatible Media Storage (`MinIO` + Automated Bucket Provisioning)
- [x] Comprehensive Test Suite (60/60 Passing) & Code Quality (`Black` / `Flake8`)
- [x] Django Admin Panel (Shared & Tenant-Scoped)
- [x] Interactive API Documentation (OpenAPI / Swagger via `drf-spectacular`)
- [x] Modular Architecture & Engineering Documentation (`docs/`)
- [x] React + TypeScript Frontend Integration ([SeatMatrix-frontend](https://github.com/mahdi-nabikhan/SeatMatrix-frontend))
- [ ] Production Deployment (`gunicorn` + `docker-compose.prod.yml` + CI/CD)