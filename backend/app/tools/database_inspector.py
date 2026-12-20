import os
import sqlite3
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

def inspect_order_payment_consistency(
    incident_id: str = "INC-2026-001"
) -> dict:
    """Read-only inspection of SQLite payment and order records."""

    database_url = os.getenv(
        "DATABASE_URL",
        "sqlite:///./recovery.db"
    )

    if not database_url.startswith("sqlite:///"):
        return {
            "status": "unsupported_database",
            "message": "This inspector currently supports SQLite."
        }

    db_path = Path(database_url.replace("sqlite:///", "", 1))

    if not db_path.exists():
        return {
            "status": "database_not_found",
            "path": str(db_path.resolve())
        }

    try:
        with sqlite3.connect(str(db_path)) as conn:
            conn.row_factory = sqlite3.Row

            payments = conn.execute(
                """SELECT payment_id, status, amount, currency, created_at
                   FROM payments WHERE incident_id = ?""",
                (incident_id,)
            ).fetchall()

            orders = conn.execute(
                """SELECT order_id, payment_id, status, created_at
                   FROM orders WHERE payment_id IN
                   (SELECT payment_id FROM payments WHERE incident_id = ?)""",
                (incident_id,)
            ).fetchall()

            outbox = conn.execute(
                """SELECT event_id, payment_id, event_type,
                          publish_status, created_at
                   FROM outbox_events WHERE payment_id IN
                   (SELECT payment_id FROM payments WHERE incident_id = ?)""",
                (incident_id,)
            ).fetchall()

        order_ids = {r["payment_id"] for r in orders}

        unmatched = [
            dict(r) for r in payments
            if r["status"].upper() in ("SUCCEEDED", "PAID")
            and r["payment_id"] not in order_ids
        ]

        return {
            "status": "success",
            "database": str(db_path.resolve()),
            "incident_id": incident_id,
            "payments": [dict(r) for r in payments],
            "orders": [dict(r) for r in orders],
            "outbox_events": [dict(r) for r in outbox],
            "successful_payments_without_orders": unmatched,
            "unmatched_count": len(unmatched)
        }

    except sqlite3.Error as exc:
        return {"status": "database_error", "error": str(exc)}
