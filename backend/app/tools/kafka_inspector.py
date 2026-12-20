import os

def inspect_kafka_health(
    topic_filter: str = "payment"
) -> dict:
    """Read-only inspection of local Kafka broker metadata."""
    bootstrap = os.getenv(
        "KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"
    )

    try:
        from confluent_kafka.admin import AdminClient

        admin = AdminClient({
            "bootstrap.servers": bootstrap
        })

        metadata = admin.list_topics(timeout=5)

        topics = [
            name for name in metadata.topics
            if not name.startswith("__")
            and (
                topic_filter.lower() in name.lower()
                or "order" in name.lower()
                or "checkout" in name.lower()
            )
        ]

        return {
            "status": "connected",
            "bootstrap_servers": bootstrap,
            "broker_count": len(metadata.brokers),
            "topics": sorted(topics),
            "warning": "Topic presence alone does not prove successful event delivery."
        }

    except ImportError:
        return {
            "status": "dependency_missing",
            "message": "Install confluent-kafka."
        }

    except Exception as exc:
        return {
            "status": "unavailable",
            "bootstrap_servers": bootstrap,
            "error": str(exc)
        }
