import json
import os
from datetime import datetime
from pathlib import Path


def main():
    """Metadaten eines Durchlaufs in json speichern"""
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    path = Path("/app/results/_metadata.json")

    message_count_per_pub = os.getenv("MESSAGE_COUNT", 0)
    publishers = os.getenv("PUBLISHERS", 0)

    metadata = {
        "run_id": os.getenv("RUN_ID"),
        "started_at": now,
        "broker": f"{os.getenv('BROKER_HOST')}:{os.getenv('BROKER_PORT')}",
        "scenario": {
            "experiment_name": os.getenv("EXPERIMENT_NAME"),
            "topic": os.getenv("TOPIC"),
            "qos": os.getenv("QOS_LEVEL"),
            "retain": os.getenv("RETAIN_MESSAGES"),
            "message_size": os.getenv("MESSAGE_SIZE"),
            "message_count_per_pub": message_count_per_pub,
            "publish_rate_per_pub": os.getenv("PUBLISH_RATE"),
            "subscriber_timeout": os.getenv("SUBSCRIBER_TIMEOUT"),
            "subscriber_expected_messages": int(message_count_per_pub)
            * int(publishers),
        },
        "scale": {"publishers": publishers, "subscribers": os.getenv("SUBSCRIBERS")},
    }

    with open(path, "w") as f:
        json.dump(metadata, f, indent=2)


if __name__ == "__main__":
    main()
