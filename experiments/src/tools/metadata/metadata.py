import json
import os
from datetime import datetime
from pathlib import Path


def main():
    """Metadaten eines Durchlaufs in json speichern"""
    now = datetime.now().isoformat()
    path = Path("/app/results/_metadata.json")

    # Szenario (Basisdaten)
    broker_type = os.getenv("BROKER_TYPE")
    scenario = {
        "experiment_name": os.getenv("EXPERIMENT_NAME"),
        "message_size": os.getenv("MESSAGE_SIZE"),
        "message_count_per_pub": os.getenv("MESSAGE_COUNT"),
        "publish_rate_per_pub": os.getenv("PUBLISH_RATE"),
        "subscriber_timeout": os.getenv("SUBSCRIBER_TIMEOUT"),
        "publishers": os.getenv("PUBLISHERS"),
        "subscribers": os.getenv("SUBSCRIBERS"),
        "security": os.getenv("SECURITY"),
    }

    # Szenario (Broker-spezifisch)
    if broker_type == "mqtt":
        scenario.update(
            {
                "topic": os.getenv("MQTT_TOPIC"),
                "qos": os.getenv("QOS_LEVEL"),
                "retain": os.getenv("RETAIN_MESSAGES"),
            }
        )
    elif broker_type == "nats":
        scenario.update(
            {"subject": os.getenv("NATS_SUBJECT"), "jetstream": os.getenv("JETSTREAM")}
        )

    # Gesamte Metadaten
    metadata = {
        "run_id": os.getenv("RUN_ID"),
        "started_at": now,
        "broker_type": broker_type,
        "scenario": scenario,
    }

    with open(path, "w") as f:
        json.dump(metadata, f, indent=2)


if __name__ == "__main__":
    main()
