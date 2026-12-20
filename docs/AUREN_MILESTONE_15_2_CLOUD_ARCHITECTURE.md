# AUREN Milestone 15.2 — Cloud Deployment Architecture

## 1. Cloud Platform Comparison (GCP vs. AWS)

| Dimension | Google Cloud Platform (Recommended) | AWS |
|---|---|---|
| **Container Hosting** | Cloud Run (serverless, auto-scales 0→N, minimal ops) | ECS Fargate (more VPC/ALB boilerplate) |
| **Managed PostgreSQL** | Cloud SQL for PostgreSQL 16 (private IP, automated PITR) | RDS PostgreSQL 16 |
| **Managed Redis** | Memorystore for Redis 7 (private VPC, TLS) | ElastiCache for Redis 7 |
| **Object Storage** | Cloud Storage (private bucket, signed URLs, S3-interop) | Amazon S3 (private bucket, presigned URLs) |
| **Secrets & Monitoring** | Secret Manager + Cloud Logging / Monitoring | Secrets Manager + CloudWatch |
| **AI Integration** | Native alignment with Google ADK & Gemini API | External API egress |

## 2. Recommended Target Architecture

- **GCP Cloud Run** (2 services: `auren-frontend` + `auren-backend`, `--min-instances=1` in prod)
- **Cloud SQL PostgreSQL 16** (Private VPC connector, automated daily backups + PITR)
- **Memorystore Redis 7** (Private VPC, in-transit encryption)
- **Google Cloud Storage** (Private bucket for `uploads/` wardrobe & visualizer media)
- **Estimated Staging Cost**: ~\$45–\$80/month (shared-core Cloud SQL + basic Memorystore + Cloud Run).
- **Estimated Production Cost**: ~\$180–\$320/month depending on traffic & HA tier.
