import asyncio
import os
from typing import Any

from nats.aio.client import Client as NATS
from nats.aio.msg import Msg

from common.base import BaseSubscriber
from common.config import SubscriberConfig
from common.helpers import CSVLogger


class NATSSubscriber(BaseSubscriber):
    def __init__(self):
        # Konfiguration laden
        config = SubscriberConfig.from_env(
            default_port=4222, topic_env="NATS_SUBJECT", default_topic="test.latency"
        )

        # Logger
        logger = CSVLogger(
            base_dir="/app/results",
            filename=config.client_id,
        )

        super().__init__(config, logger)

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

            # Stream erstellen
            try:
                await self.jetstream.add_stream(
                    name="stream", subjects=[self.config.topic]
                )
            except Exception as e:
                print(f"Fehler: {e}")

        print(f"NATS{' JetStream' if self.use_jetstream else ''} Subscriber verbunden")

    async def subscribe(self):
        # Callback Funktion zur Verarbeitung einer Nachricht
        async def _callback(msg: Msg):
            await self.handle_payload(msg.data)
            if self.use_jetstream:
                # JetStream Acknowledgement
                await msg.ack_sync()

        if self.use_jetstream:
            assert self.jetstream
            await self.jetstream.subscribe(
                self.config.topic, durable=self.config.client_id, cb=_callback
            )
        else:
            await self.client.subscribe(self.config.topic, cb=_callback)

        print(
            f"NATS{' JetStream' if self.use_jetstream else ''} Subject {self.config.topic} abonniert"
        )

    async def shutdown(self):
        print("NATS Shutdown...")
        await self.client.close()
        self.logger.close()
        print(f"NATS{' JetStream' if self.use_jetstream else ''} Subscriber beendet")


if __name__ == "__main__":
    subscriber = NATSSubscriber()
    asyncio.run(subscriber.run())
