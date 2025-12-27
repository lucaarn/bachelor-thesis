import asyncio
import os
from typing import Optional

from aiomqtt import Client, ProtocolVersion

from common.base import BaseSubscriber
from common.config import SubscriberConfig
from common.helpers import CSVLogger


class MQTTSubscriber(BaseSubscriber):
    def __init__(self):
        # Konfiguration laden
        config = SubscriberConfig.from_env(
            default_port=1883, topic_env="MQTT_TOPIC", default_topic="test/latency"
        )

        # Logger
        logger = CSVLogger(
            base_dir="/app/results",
            filename=config.client_id,
        )

        super().__init__(config, logger)

        # MQTT-spezifische Konfiguration
        self.qos = int(os.getenv("QOS_LEVEL", 1))

        # MQTT Client
        self.client: Optional[Client] = None

    async def connect(self):
        params = {
            "hostname": self.config.broker_host,
            "port": self.config.broker_port,
            "protocol": ProtocolVersion.V5,
        }

        if self.config.security_enabled:
            params["tls_context"] = self.get_tls_context()
            params["username"] = self.config.username
            params["password"] = self.config.password

        self.client = Client(**params)
        await self.client.__aenter__()
        print("MQTT Subscriber verbunden")

    async def subscribe(self):
        assert self.client is not None
        await self.client.subscribe(self.config.topic, qos=self.qos)
        print(f"MQTT Topic {self.config.topic} abonniert")

        self._message_task = asyncio.create_task(self._message_loop())

    async def _message_loop(self):
        assert self.client is not None
        async for msg in self.client.messages:
            payload = msg.payload
            if isinstance(payload, bytes):
                await self.handle_payload(payload)
            else:
                print(f"Ignoring payload of type {type(payload)}: {payload}")

    async def shutdown(self):
        if self._message_task:
            self._message_task.cancel()
            try:
                await self._message_task
            except asyncio.CancelledError:
                pass

        if self.client is not None:
            await self.client.__aexit__(None, None, None)
        self.logger.close()
        print("MQTT Subscriber beendet")


if __name__ == "__main__":
    subscriber = MQTTSubscriber()
    asyncio.run(subscriber.run())
