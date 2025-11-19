import asyncio

from nats.aio.client import Client as NATS

from common.base import BasePublisher
from common.config import PublisherConfig
from common.data_logger import CSVLogger
from common.helpers import create_message_with_size


class NATSPublisher(BasePublisher):
    def __init__(self):
        # Konfiguration laden
        config = PublisherConfig.from_env(
            default_port=4222, topic_env="NATS_TOPIC", default_topic="test.latency"
        )

        # Logger
        logger = CSVLogger(
            base_dir="/app/results",
            client_id=config.client_id,
        )

        super().__init__(config, logger, create_message_with_size)

        # NATS Client
        self.client = NATS()

    async def connect(self):
        await self.client.connect(
            f"nats://{self.config.broker_host}:{self.config.broker_port}",
            name=self.config.client_id,
        )
        print("NATS Publisher verbunden")

    async def send_message(self, payload: bytes):
        await self.client.publish(subject=self.config.topic, payload=payload)

    async def shutdown(self):
        print("NATS Shutdown...")
        await self.client.drain()
        print("NATS Publisher beendet")


if __name__ == "__main__":
    publisher = NATSPublisher()
    asyncio.run(publisher.run())
