import asyncio
import time

from nats.aio.client import Client as NATS

from common.config import BrokerConfig, PublisherConfig
from common.data_logger import CSVLogger
from common.message import create_message_with_size


class NATSPublisher:
    def __init__(self):
        # Konfigurationen laden
        self.broker_config = BrokerConfig.from_env(default_port=1883)
        self.config = PublisherConfig.from_env(
            topic_env="NATS_TOPIC", default_topic="test.latency"
        )

        # NATS Client
        self.client = NATS()
        self.connected = False

        # Metriken
        self.published_count = 0

        # Logger
        self.logger = CSVLogger(
            base_dir="/app/results", client_id=self.config.client_id
        )

    async def connect(self):
        """Verbindung zum NATS Broker aufbauen"""
        try:
            await self.client.connect(
                f"nats://{self.broker_config.host}:{self.broker_config.port}",
                name=self.config.client_id,
            )
            self.connected = True
        except Exception as e:
            print(f"Connection failed: {e}")

    async def publish(self):
        """Nachrichten senden"""
        interval = 1.0 / self.config.publish_rate

        for i in range(self.config.message_count):
            # Inhalt generieren und serialisieren
            timestamp = time.time_ns()
            message_id = f"{self.config.client_id}_{i}"
            message_data = {"message_id": message_id, "timestamp": timestamp}
            message = create_message_with_size(message_data, self.config.message_size)

            # Nachricht publishen
            await self.client.publish(
                subject=self.config.topic, payload=message.encode("utf-8")
            )

            self.published_count += 1

            # Fortschritt
            if self.published_count % 100 == 0:
                print(f"Gesendet: {self.published_count}")

            # Metriken in CSV speichern
            metric = {
                "publisher_id": self.config.client_id,
                "message_id": message_id,
                "sequence_no": i,
                "message_size": self.config.message_size,
                "publish_ts_ns": timestamp,
            }
            self.logger.write_row(metric)

            await asyncio.sleep(interval)

        # Auf Ankunft aller Nachrichten vor Schließen der Verbindung warten
        await asyncio.sleep(2)

    async def run(self):
        try:
            await self.connect()
            await self.publish()
        except Exception as e:
            print(f"Error: {e}")
        finally:
            if self.client.is_connected:
                await self.client.drain()
            self.logger.close()


if __name__ == "__main__":
    publisher = NATSPublisher()
    asyncio.run(publisher.run())
