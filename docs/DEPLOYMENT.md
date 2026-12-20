# Deployment Guide

AUREN supports two primary operating modes:
1. **Local-First Free Stack** (recommended for local development): FastAPI + SQLite + Next.js App Router, with zero mandatory external infrastructure.
2. **Integrated Container Stack (Podman / Docker Compose)**: Full multi-service topology with PostgreSQL, Redpanda/Kafka, AUREN Backend, AUREN Frontend, and RECON Recovery Agent.

## 1. Local-First Free Stack Setup

### Backend (FastAPI + SQLite)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
# Edit .env with local development keys (leave KAFKA_ENABLED=false for standalone mode)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend (Next.js App Router)
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. API documentation is served at `http://localhost:8000/docs`.

## 2. Integrated Container Deployment

Container builds and Podman/Docker deployment parity were validated alongside RECON:
- `backend/Dockerfile` — Python 3.12 FastAPI service
- `frontend/Dockerfile` — Production Next.js standalone build
- `docker-compose.yml` — Service orchestration and network configuration

### Required Environment Variables
See `.env.example` for the complete list, including:
- `DATABASE_URL`
- `SECRET_KEY` / `MEASUREMENT_ENCRYPTION_KEY`
- `GOOGLE_API_KEY` (optional for live Gemini/ADK calls)
- `RECON_KAFKA_ENABLED`, `RECON_KAFKA_BOOTSTRAP_SERVERS`, `RECON_SERVICE_TOKEN`, `RECON_HMAC_SECRET`
