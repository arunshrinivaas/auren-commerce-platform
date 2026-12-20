# Known Limitations

1. **Catalogue Imagery Coverage**: Out of 100 curated products, 65 products have published primary photography (`READY` / **The Collection**), while 35 products remain in `COMING_SOON` presentation state awaiting studio/generated photography batches.
2. **Enquiry-Only Products**: Products without approved inventory receipts remain discoverable in presentation mode (`is_purchasable = false`) with enquiry workflows rather than checkout.
3. **Optional External LLM / Image Generation Quotas**: Live Google ADK/Gemini and image-generation calls require valid API credentials and respect provider rate limits (`HTTP 429` quota boundaries). Core commerce, deterministic fit, inventory, and outbox workflows operate without external LLM dependency.
4. **Digital Human Reconstruction**: The MediaPipe + Meta MHR multi-view fitting pipeline provides confidence-scored measurements and customer-specific GLB models; manual measurement review and confirmation remain supported as a validation/recovery path.
5. **Licensing**: Repository licensing (`LICENSE`) is currently undecided pending final owner selection.
