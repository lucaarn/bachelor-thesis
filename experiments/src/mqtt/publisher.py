import asyncio
import os
from typing import Optional

from aiomqtt import Client

from common.base import BasePublisher
from common.config import PublisherConfig
from common.data_logger import CSVLogger
from common.helpers import create_message_with_size


class MQTTPublisher(BasePublisher):
    def __init__(self):
        # Konfiguration laden
        config = PublisherConfig.from_env(
            default_port=1883, topic_env="MQTT_TOPIC", default_topic="test/latency"
        )

        # Logger
        logger = CSVLogger(
            base_dir="/app/results",
            client_id=config.client_id,
        )

        super().__init__(config, logger, create_message_with_size)

        # MQTT-spezifische Konfiguration
        self.qos = int(os.getenv("QOS_LEVEL", 1))
        self.retain = os.getenv("RETAIN_MESSAGES", "false").lower() == "true"

        # MQTT Client
        self.client: Optional[Client] = None

    async def connect(self):
        self.client = Client(self.config.broker_host, self.config.broker_port)
        self._client_context = self.client.__aenter__()
        await self._client_context
        print("MQTT Publisher verbunden")

    async def send_message(self, payload: bytes):
        assert self.client is not None
        await self.client.publish(
            self.config.topic, payload, qos=self.qos, retain=self.retain
        )

    async def shutdown(self):
        if self.client is not None:
            await self.client.__aexit__(None, None, None)
        self.logger.close()
        print("MQTT Publisher beendet")


if __name__ == "__main__":
    publisher = MQTTPublisher()
    asyncio.run(publisher.run())
