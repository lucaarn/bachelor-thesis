import asyncio

from nats.aio.client import Client as NATS

from common.base import BaseSubscriber
from common.config import SubscriberConfig
from common.data_logger import CSVLogger


class NATSSubscriber(BaseSubscriber):
    def __init__(self):
        # Konfiguration laden
        config = SubscriberConfig.from_env(
            default_port=4222, topic_env="NATS_TOPIC", default_topic="test.latency"
        )

        # Logger
        logger = CSVLogger(
            base_dir="/app/results",
            client_id=config.client_id,
        )

        super().__init__(config, logger)

        # NATS Client
        self.client = NATS()

    async def connect(self):
        await self.client.connect(
            f"nats://{self.config.broker_host}:{self.config.broker_port}",
            name=self.config.client_id,
        )
        print("NATS Subscriber verbunden")

    async def subscribe(self):
        # Callback Funktion zur Verarbeitung einer Nachricht
        async def _callback(msg):
            await self.handle_payload(msg.data)

        await self.client.subscribe(self.config.topic, cb=_callback)
        print(f"NATS Subject {self.config.topic} abonniert")

    async def shutdown(self):
        print("NATS Shutdown...")
        await self.client.drain()
        self.logger.close()
        print("NATS Subscriber beendet")


if __name__ == "__main__":
    subscriber = NATSSubscriber()
    asyncio.run(subscriber.run())
