import os
from dataclasses import dataclass
from datetime import datetime


@dataclass
class BrokerConfig:
    host: str
    port: int

    @classmethod
    def from_env(cls, default_port: int):
        return cls(
            host=os.getenv("BROKER_HOST", "localhost"),
            port=int(os.getenv("BROKER_PORT", default_port)),
        )


@dataclass
class PublisherConfig:
    client_id: str
    topic: str
    message_size: int
    message_count: int
    publish_rate: int

    @classmethod
    def from_env(cls, topic_env: str, default_topic: str):
        hostname = os.getenv("HOSTNAME", str(datetime.now().timestamp()))
        return cls(
            client_id=f"publisher_{hostname}",
            topic=os.getenv(topic_env, default_topic),
            message_size=int(os.getenv("MESSAGE_SIZE", 100)),
            message_count=int(os.getenv("MESSAGE_COUNT", 1000)),
            publish_rate=int(os.getenv("PUBLISH_RATE", 10)),
        )


@dataclass
class SubscriberConfig:
    client_id: str
    topic: str
    message_size: int
    publish_rate: int
    timeout_seconds: int

    @classmethod
    def from_env(cls, topic_env: str, default_topic: str):
        hostname = os.getenv("HOSTNAME", str(datetime.now().timestamp()))
        return cls(
            client_id=f"subscriber_{hostname}",
            topic=os.getenv(topic_env, default_topic),
            message_size=int(os.getenv("MESSAGE_SIZE", 100)),
            publish_rate=int(os.getenv("PUBLISH_RATE", 10)),
            timeout_seconds=int(os.getenv("SUBSCRIBER_TIMEOUT", 5)),
        )
