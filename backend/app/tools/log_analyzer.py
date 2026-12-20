import os
from pathlib import Path

def search_application_logs(
    query: str = "INC-2026-001",
    max_results: int = 50
) -> dict:
    """Read-only search of the configured application log."""
    path = Path(os.getenv("LOG_FILE", "./data/application.log"))

    if not path.exists():
        return {
            "status": "log_not_found",
            "path": str(path)
        }

    results = []

    try:
        with path.open("r", encoding="utf-8", errors="replace") as file:
            for line_number, line in enumerate(file, 1):
                if query.lower() in line.lower() or any(
                    word in line.lower()
                    for word in ("error", "exception", "failed", "timeout", "schema")
                ):
                    results.append({
                        "line": line_number,
                        "message": line.strip()[:1000]
                    })

                if len(results) >= min(max_results, 200):
                    break

        return {
            "status": "success",
            "path": str(path),
            "matches": results,
            "match_count": len(results)
        }

    except OSError as exc:
        return {"status": "read_error", "error": str(exc)}
