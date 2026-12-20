export function getServerBackendUrl(): string {
  return (
    process.env.BACKEND_API_URL ||
    process.env.AUREN_API_URL ||
    process.env.NEXT_PUBLIC_API_BASE_URL ||
    "http://127.0.0.1:8000"
  )
    .replace(/\/+$/, "")
    .replace(/\/api\/v1$/, "");
}

export const SITE_NAME = process.env.NEXT_PUBLIC_SITE_NAME || "AUREN";
