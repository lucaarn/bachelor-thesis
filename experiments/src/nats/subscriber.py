import asyncio
import json
import threading
import time

from nats.aio.client import Client as NATS

from common.config import BrokerConfig, SubscriberConfig
from common.data_logger import CSVLogger


class NATSSubscriber:
    def __init__(self):
        # Konfigurationen laden
        self.broker_config = BrokerConfig.from_env(default_port=1883)
        self.config = SubscriberConfig.from_env(
            topic_env="NATS_TOPIC", default_topic="test.latency"
        )

        # NATS Client
        self.client = NATS()
        self.connected = False

        # Metriken
        self.received_count = 0

        # Logger
        self.logger = CSVLogger(
            base_dir="/app/results",
            client_id=self.config.client_id,
        )

        # Timeout
        self.shutdown_timer = None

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

    async def message_handler(self, message):
        """Callback für eingehende Nachrichten"""
        receive_time = time.time_ns()

        try:
            # Nachricht dekodieren
            payload = json.loads(message.data.decode("utf-8"))

            # Metriken berechnen
            message_id = payload["message_id"]
            send_time = payload["timestamp"]
            latency_ns = receive_time - send_time

            # Metriken in CSV speichern
            metric = {
                "subscriber_id": self.config.client_id,
                "message_id": message_id,
                "subscriber_recv_ts_ns": receive_time,
                "latency_ns": latency_ns,
            }
            self.logger.write_row(metric)
            self.received_count += 1

            # Fortschritt
            if self.received_count % 100 == 0:
                print(f"Empfangen: {self.received_count}")

        except Exception as e:
            print(f"Error while processing the message: {e}")

        finally:
            await self.reset_shutdown_timer()

    async def reset_shutdown_timer(self):
        """Setzt bei Empfang einer Nachricht Shutdown-Timer zurück"""
        if self.shutdown_timer:
            self.shutdown_timer.cancel()

        self.shutdown_timer = threading.Timer(
            self.config.timeout_seconds, self.shutdown
        )
        self.shutdown_timer.start()

    async def shutdown(self):
        """Schließt Verbindungen nach Timeout"""
        await self.client.drain()
        self.logger.close()

    async def subscribe(self):
        """Topic abonnieren"""
        await self.client.subscribe(subject=self.config.topic, cb=self.message_handler)

    async def run(self):
        try:
            await self.connect()
            await self.subscribe()
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    subscriber = NATSSubscriber()
    asyncio.run(subscriber.run())
