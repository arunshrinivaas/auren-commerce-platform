# AUREN — Performance Baseline & Target SLAs

## 1. Measured Local Baseline (`2026-12-16`)

### Backend API Latency (`127.0.0.1:8000`, N=40 sequential requests, 100 products, SQLite `delete` mode)

| Endpoint | p50 (ms) | p95 (ms) | p99 (ms) | Notes |
| :--- | :---: | :---: | :---: | :--- |
| `GET /api/v1/health` | 0.54 | 1.44 | 2.66 | Process baseline |
| `GET /api/v1/categories` | 1.10 | 1.67 | 1.69 | 21 categories + product count |
| `GET /api/v1/products?page_size=24` | 4.31 | 7.89 | 11.81 | Eager `selectinload` across 24 items |
| `GET /api/v1/products?department=clothing&page_size=24` | 4.55 | 6.13 | 7.52 | Department join filter |
| `GET /api/v1/products/boxy-poplin-overshirt` | 2.42 | 2.70 | 2.73 | Single PDP + variants + images |

### Database & Frontend Footprint
- **SQLite (`backend/auren_commerce.db`)**: `1,404,928` bytes (`1.40 MB`), `129` indexes, `journal_mode=delete`, `synchronous=2` (`FULL`).
- **Frontend Production Bundle (`.next/static/chunks`)**: `22` JS files (`755.2 KB` raw), `1` CSS file (`48.2 KB` raw).
- **Image Assets (`frontend/public/images`)**: `60` files totaling `17.15 MB` (served via unoptimised `<img>` tags).

---

## 2. Production Performance Targets (SLAs)

| Metric | Baseline (Local 1-User) | Production Target (100+ Concurrent Users) | Key Enabler |
| :--- | :---: | :---: | :--- |
| **Commerce API p50 / p95 / p99** | 4.3 / 7.9 / 11.8 ms | `< 35ms` / `< 120ms` / `< 250ms` | Postgres `asyncpg` pool + Redis/ISR catalogue cache |
| **DB Query Latency (p95)** | `< 5ms` | `< 15ms` (reads), `< 30ms` (checkout tx) | Postgres indexes + `SELECT FOR UPDATE` |
| **Catalogue Search Latency (p95)** | `~5ms` (`ILIKE` @ 100 rows) | `< 40ms` (@ 10k SKUs) | `pg_trgm` / `tsvector` + hybrid vector retrieval |
| **RAG First-Token Latency (TTFT)** | N/A *(not implemented)* | `< 700ms` (p50), `< 1,400ms` (p95) | Precomputed query embedding + streamed LLM response |
| **Frontend LCP / INP / CLS** | Unmeasured in RUM | `LCP < 2.0s`, `INP < 150ms`, `CLS < 0.05` | `next/image` AVIF/WebP + ISR + CSS Modules |
| **Concurrent Request Handling** | Single-writer SQLite lock risk | `>= 200 req/s` sustained, `0` lock errors | Multi-worker Uvicorn + Postgres connection pool |
| **5xx Error Rate** | `0%` (local) | `< 0.1%` | Health checks, timeouts, circuit breakers, idempotency |
