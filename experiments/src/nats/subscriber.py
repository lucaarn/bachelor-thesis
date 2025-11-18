import asyncio
import json
import signal
import time

from nats.aio.client import Client as NATS

from common.config import BrokerConfig, SubscriberConfig
from common.data_logger import CSVLogger


class NATSSubscriber:
    def __init__(self):
        # Konfigurationen laden
        self.broker_config = BrokerConfig.from_env(default_port=4222)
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
        self._shutdown_event = asyncio.Event()
        self._shutdown_timer_handle = None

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
            self._shutdown_event.set()

    async def _schedule_shutdown(self):
        """Shutdown nach Timeout"""
        if self._shutdown_timer_handle:
            self._shutdown_timer_handle.cancel()

        loop = asyncio.get_running_loop()

        def _timeout():
            self._shutdown_event.set()

        self._shutdown_timer_handle = loop.call_later(
            self.config.timeout_seconds, _timeout
        )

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
            await self._schedule_shutdown()

    async def shutdown(self):
        """Schließt Verbindungen nach Timeout"""
        try:
            if self._shutdown_timer_handle:
                self._shutdown_timer_handle.cancel()
                self._shutdown_timer_handle = None
            if self.connected:
                await self.client.drain()
        finally:
            self.logger.close()

    async def subscribe(self):
        """Topic abonnieren"""
        await self.client.subscribe(subject=self.config.topic, cb=self.message_handler)
        await self._schedule_shutdown()

    async def run(self):
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, self._shutdown_event.set)
            except NotImplementedError:
                pass

        try:
            await self.connect()
            if not self.connected:
                return
            await self.subscribe()

            await self._shutdown_event.wait()

        except Exception as e:
            print(f"Error: {e}")
        # finally:
        #     await self.shutdown()


if __name__ == "__main__":
    subscriber = NATSSubscriber()
    asyncio.run(subscriber.run())
