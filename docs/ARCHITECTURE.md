# AUREN Architecture Overview

AUREN is an AI-native luxury men's lifestyle e-commerce platform built with a **Next.js App Router** frontend, a **FastAPI** asynchronous Python backend, **Google ADK** multi-agent orchestration, a **Transactional Outbox + Kafka** event backbone, and an independent integration with the **RECON Autonomous Recovery Platform**.

## High-Level System Architecture

```mermaid
flowchart TB
    subgraph Client["Customer & Curator Browser"]
        UI["Next.js 16 App Router (React 19 / TypeScript)"]
        TryOn["Three.js 3D Try-On & Digital Human Viewer"]
    end

    subgraph BFF["Next.js BFF Layer"]
        Proxy["/api/commerce/[...path] Proxy"]
    end

    subgraph Backend["AUREN FastAPI Backend"]
        API["Commerce & Intelligence Routers (/api/v1/*)"]
        ADK["Google ADK Orchestrator & TaskGateway"]
        RAG["Product & Editorial RAG Engine"]
        Fit["Deterministic Fit & Encrypted Measurement Service"]
        Outbox["Transactional Outbox Worker"]
    end

    subgraph Storage["Persistence & Messaging"]
        DB["SQLite (Local-First) / PostgreSQL (Optional)"]
        Media["Local Static & Private Media Storage"]
        Kafka["Apache Kafka / Redpanda"]
    end

    subgraph External["Autonomous Recovery"]
        RECON["RECON Recovery Agent Platform"]
    end

    UI --> Proxy
    TryOn --> Proxy
    Proxy --> API
    API --> ADK
    API --> RAG
    API --> Fit
    API --> DB
    API --> Media
    DB --> Outbox
    Outbox --> Kafka
    Kafka --> RECON
    RECON -->|"Signed Recovery Actions (HMAC / Bearer)"| API
```

## Core Architectural Principles

1. **Local-First & Free-Stack by Default**: Runs cleanly with SQLite (`auren_commerce.db`), local media storage, and optional Redis/Kafka/PostgreSQL.
2. **Domain-Driven FastAPI Modules**: Commerce, intelligence, curation, inventory, and internal recovery endpoints live under `backend/app/commerce/` with clear router/service/model boundaries.
3. **Deterministic Fit & Privacy-First Intelligence**: Raw body measurements are AES-256-GCM encrypted at rest (`customer_measurement_profiles`) and never sent to external LLMs.
4. **Transactional Outbox Event Reliability**: Order, payment, inventory, and shipment domain events are persisted atomically in the `outbox_events` table before asynchronous Kafka publication.
5. **Bounded Recovery Integration**: RECON consumes AUREN's domain events, investigates incidents, and executes only human-approved, schema-validated recovery actions against AUREN's `/api/v1/internal/recovery/*` endpoints.

## Related Documentation

- [Backend Architecture](BACKEND_ARCHITECTURE.md)
- [Frontend Architecture](FRONTEND_ARCHITECTURE.md)
- [Database Schema](DATABASE_SCHEMA.md)
- [AI & RAG Architecture](AI_AND_RAG_ARCHITECTURE.md)
- [Event-Driven Architecture](EVENT_DRIVEN_ARCHITECTURE.md)
- [RECON Integration](RECON_INTEGRATION.md)
