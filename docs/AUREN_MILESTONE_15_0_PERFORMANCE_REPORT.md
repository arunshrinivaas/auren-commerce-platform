# AUREN Milestone 15.0 — Performance & Cost Efficiency Report

## 1. Deterministic-First Execution

- Size recommendations (`fit_service`), personalisation ranking (`personalisation_service`), outfit compatibility (`commerce_intelligence_service`), and verified care parsing (`parse_verified_product_care`) execute deterministically in-process without unnecessary LLM calls or token spend.
- Repeated external calls are protected by `retry_with_backoff` (exponential backoff + jitter) and `ProviderCircuitBreaker` (preventing cascading timeouts when a provider is down).

## 2. Measured Latency

- Backend full test suite (84 tests including SQLite migrations, encryption, RAG, workflows, and concurrent assistant calls) completes in under 45s.
- Deterministic `complete_look` + `discover` evaluation scenarios complete well under the 2000ms threshold.
