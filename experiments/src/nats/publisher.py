import asyncio
import os
from typing import Any
from uuid import uuid4

from nats.aio.client import Client as NATS

from common.base import BasePublisher
from common.config import PublisherConfig
from common.helpers import CSVLogger, create_message_with_size


class NATSPublisher(BasePublisher):
    def __init__(self):
        # Konfiguration laden
        config = PublisherConfig.from_env(
            default_port=4222, topic_env="NATS_SUBJECT", default_topic="test.latency"
        )

        # Logger
        logger = CSVLogger(
            base_dir="/app/results",
            filename=config.client_id,
        )

        super().__init__(config, logger, create_message_with_size)

        # NATS-spezifische Konfiguration
        self.use_jetstream = os.getenv("JETSTREAM", "false").lower() == "true"

        # NATS Client
        self.client = NATS()
        self.jetstream = None

    async def connect(self):
        params: dict[str, Any] = {
            "servers": f"nats://{self.config.broker_host}:{self.config.broker_port}",
            "name": self.config.client_id,
        }

        if self.config.security_enabled:
            params["tls"] = self.get_tls_context()
            params["tls_hostname"] = "localhost"
            params["user"] = self.config.username
            params["password"] = self.config.password

        await self.client.connect(**params)

        if self.use_jetstream:
            # JetStream Context
            self.jetstream = self.client.jetstream()

        print(f"NATS{' JetStream' if self.use_jetstream else ''} Publisher verbunden")

    async def send_message(self, payload: bytes):
        if self.use_jetstream:
            assert self.jetstream
            await self.jetstream.publish(
                subject=self.config.topic,
                payload=payload,
                headers={"Nats-Msg-Id": uuid4().hex},
            )
        else:
            await self.client.publish(subject=self.config.topic, payload=payload)

    async def shutdown(self):
        print("NATS Shutdown...")
        await self.client.close()
        print(f"NATS{' JetStream' if self.use_jetstream else ''} Publisher beendet")


if __name__ == "__main__":
    publisher = NATSPublisher()
    asyncio.run(publisher.run())
