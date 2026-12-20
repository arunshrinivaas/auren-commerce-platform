# AI & RAG Architecture

AUREN's intelligence layer combines **Google ADK** agent orchestration, a **TaskGateway** approval and execution-trace framework, deterministic fit/geometry engines, **MediaPipe + Meta MHR** multi-view body reconstruction, and product-grounded **RAG** retrieval.

## Contextual Intelligence & RAG Flow

```mermaid
flowchart LR
    Customer["Customer Context (Profile, Wardrobe, Orders, Consents)"] --> Gateway["TaskGateway & Privacy Guard"]
    Query["Storefront / PDP / Stylist Trigger"] --> Gateway
    Gateway --> ADK["Google ADK Orchestrator"]
    ADK --> RAG["Catalogue & Editorial RAG Retriever"]
    ADK --> Fit["Deterministic Fit Engine (Local Decrypted Measurements)"]
    ADK --> Stylist["Personal Stylist & Wardrobe Matcher"]
    ADK --> Care["Post-Purchase Care & Fabric Grounding"]
    RAG --> DB["SQLite Product & Variant Grounding"]
    Fit --> Result["Contextual UI Response (No Raw Measurements Sent to LLM)"]
    Stylist --> Result
    Care --> Result
```

## Key Architectural Safeguards

1. **Zero Raw Measurements Sent to LLMs**: `customer_measurement_profiles` are decrypted locally in memory by the deterministic fit service (`fit_service.py`) to compute size recommendations and ease tolerances. Only abstract sizing outcomes (e.g., recommended size and fit notes) are surfaced to orchestration layers.
2. **Camera-Based Digital Human Pipeline**: Guided smartphone video capture validates framing, pose, and lighting, runs **MediaPipe Pose Landmarker** + **Meta MHR** multi-view identity fitting, outputs a customer-specific GLB + confidence-scored measurements, and requires explicit customer approval before encrypted persistence.
3. **Authoritative Product Grounding**: Stylist, Visualizer, and Care agents query live `products` and `product_variants` tables so recommendations respect real `availability_state` and `fabric_and_care` metadata.
4. **Explicit Consent & Human-in-the-Loop**: Personalisation, camera capture, and multi-step autonomous commerce workflows require explicit consent records and approval checkpoints before executing mutations.
