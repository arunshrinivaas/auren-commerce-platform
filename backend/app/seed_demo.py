import os
import sqlite3
from dotenv import load_dotenv

load_dotenv()

database_url = os.getenv(
    "DATABASE_URL",
    "sqlite:///./ecommerce_recovery.db"
)

if not database_url.startswith("sqlite:///"):
    raise ValueError("This MVP seed script requires SQLite.")

db_path = database_url.replace("sqlite:///", "", 1)

os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

conn = sqlite3.connect(db_path)

conn.executescript("""
CREATE TABLE IF NOT EXISTS payments (
    payment_id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL,
    status TEXT NOT NULL,
    amount REAL NOT NULL,
    currency TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    payment_id TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS outbox_events (
    event_id TEXT PRIMARY KEY,
    payment_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    publish_status TEXT NOT NULL,
    created_at TEXT NOT NULL
);
""")

conn.executemany("""
INSERT OR IGNORE INTO payments
(payment_id, incident_id, status, amount, currency, created_at)
VALUES (?, ?, ?, ?, ?, ?)
""", [
    ("PAY-1001", "INC-2026-001", "SUCCEEDED", 1499, "INR",
     "2026-12-16T10:01:00Z"),
    ("PAY-1002", "INC-2026-001", "SUCCEEDED", 799, "INR",
     "2026-12-16T10:03:00Z"),
    ("PAY-1003", "INC-2026-001", "FAILED", 499, "INR",
     "2026-12-16T10:04:00Z")
])

conn.executemany("""
INSERT OR IGNORE INTO orders
(order_id, payment_id, status, created_at)
VALUES (?, ?, ?, ?)
""", [
    ("ORD-9001", "PAY-1001", "CONFIRMED",
     "2026-12-16T10:01:04Z")
])

conn.executemany("""
INSERT OR IGNORE INTO outbox_events
(event_id, payment_id, event_type, publish_status, created_at)
VALUES (?, ?, ?, ?, ?)
""", [
    ("EVT-7001", "PAY-1001", "payment.succeeded",
     "PUBLISHED", "2026-12-16T10:01:01Z"),
    ("EVT-7002", "PAY-1002", "payment.succeeded",
     "PENDING", "2026-12-16T10:03:01Z")
])

conn.commit()
conn.close()

print("SQLite demo database initialized.")
print("Database:", db_path)
print("Incident: INC-2026-001")
print("Seeded payments: 3")
print("Seeded orders: 1")
print("Seeded outbox events: 2")
