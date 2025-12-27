import asyncio
import os
from typing import Optional

from aiomqtt import Client, ProtocolVersion

from common.base import BasePublisher
from common.config import PublisherConfig
from common.helpers import CSVLogger, create_message_with_size


class MQTTPublisher(BasePublisher):
    def __init__(self):
        # Konfiguration laden
        config = PublisherConfig.from_env(
            default_port=1883, topic_env="MQTT_TOPIC", default_topic="test/latency"
        )

        # Logger
        logger = CSVLogger(
            base_dir="/app/results",
            filename=config.client_id,
        )

        super().__init__(config, logger, create_message_with_size)

        # MQTT-spezifische Konfiguration
        self.qos = int(os.getenv("QOS_LEVEL", 1))
        self.retain = os.getenv("RETAIN_MESSAGES", "false").lower() == "true"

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
        print("MQTT Publisher verbunden")

    async def send_message(self, payload: bytes):
        if self.client is not None:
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
