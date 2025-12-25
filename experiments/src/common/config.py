import os
from dataclasses import dataclass
from datetime import datetime


def _env_str(name: str, default: str) -> str:
    return os.getenv(name, default)


def _env_int(name: str, default: int) -> int:
    val = os.getenv(name)
    return int(val) if val is not None else default


def _env_bool(name: str, default: str) -> bool:
    return os.getenv(name, default).lower() == "true"


def _hostname_default() -> str:
    return os.getenv("HOSTNAME", str(datetime.now().timestamp()))


@dataclass
class BaseConfig:
    broker_host: str
    broker_port: int
    client_id: str
    topic: str
    message_size: int
    publish_rate: int
    security_enabled: bool
    username: str
    password: str

    @classmethod
    def _build_common(
        cls, default_port: int, topic_env: str, default_topic: str, role: str
    ):
        hostname = _hostname_default()
        return {
            "broker_host": _env_str("BROKER_HOST", "localhost"),
            "broker_port": _env_int("BROKER_PORT", default_port),
            "client_id": f"{role}_{hostname}",
            "topic": _env_str(topic_env, default_topic),
            "message_size": _env_int("MESSAGE_SIZE", 100),
            "publish_rate": _env_int("PUBLISH_RATE", 10),
            "security_enabled": _env_bool("SECURITY", "false"),
            "username": "username",
            "password": "password",
        }


@dataclass
class PublisherConfig(BaseConfig):
    message_count: int

    @classmethod
    def from_env(cls, default_port: int, topic_env: str, default_topic: str):
        common = cls._build_common(
            default_port, topic_env, default_topic, role="publisher"
        )
        return cls(**common, message_count=_env_int("MESSAGE_COUNT", 1000))


@dataclass
class SubscriberConfig(BaseConfig):
    timeout_seconds: int

    @classmethod
    def from_env(cls, default_port: int, topic_env: str, default_topic: str):
        common = cls._build_common(
            default_port, topic_env, default_topic, role="subscriber"
        )
        return cls(**common, timeout_seconds=_env_int("SUBSCRIBER_TIMEOUT", 5))
