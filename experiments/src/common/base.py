import abc
import asyncio
import json
import ssl
import time
from typing import Callable, Dict

from common.config import PublisherConfig, SubscriberConfig
from common.helpers import CSVLogger


class BasePublisher(abc.ABC):
    def __init__(
        self,
        config: PublisherConfig,
        logger: CSVLogger,
        message_factory: Callable[[Dict, int], bytes],
    ):
        self.config = config
        self.logger = logger
        self.message_factory = message_factory

        # Gesendete Nachrichten (Abbruchbedingung und Fortschrittsanzeige)
        self.published_count = 0

    @abc.abstractmethod
    async def connect(self):
        """Verbindung zum Broker herstellen"""
        raise NotImplementedError

    @abc.abstractmethod
    async def send_message(self, payload: bytes):
        """Versenden einer Nachricht"""
        raise NotImplementedError

    @abc.abstractmethod
    async def shutdown(self):
        """Schließt alle Verbindungen und beendet Client"""
        raise NotImplementedError

    def get_tls_context(self):
        ctx = ssl.create_default_context(purpose=ssl.Purpose.SERVER_AUTH)
        ctx.load_verify_locations("/app/certs/ca.crt")
        return ctx

    async def publish_loop(self):
        interval = 1.0 / self.config.publish_rate

        for i in range(self.config.message_count):
            # Inhalt generieren und serialisieren
            timestamp = time.time_ns()
            message_id = f"{self.config.client_id}_{i}"
            message_data = {"message_id": message_id, "timestamp": timestamp}
            payload = self.message_factory(message_data, self.config.message_size)

            # Nachricht publishen
            await self.send_message(payload)

            # Metriken in CSV schreiben
            self.logger.write_row(
                {
                    "publisher_id": self.config.client_id,
                    "message_id": message_id,
                    "sequence_no": i,
                    "message_size": self.config.message_size,
                    "publish_ts_ns": timestamp,
                }
            )

            # Fortschrittsanzeige
            self.published_count += 1
            if self.published_count % 100 == 0:
                print(f"Gesendet: {self.published_count}")

            await asyncio.sleep(interval)

        # Auf Ankunft aller Nachricht vor Schließen der Verbindung warten
        await asyncio.sleep(2)

    async def run(self):
        try:
            await self.connect()
            await self.publish_loop()
        finally:
            await self.shutdown()


class BaseSubscriber(abc.ABC):
    """Abstrakte Klasse für MQTT und NATS Subscriber"""

    def __init__(self, config: SubscriberConfig, logger: CSVLogger):
        self.config = config
        self.logger = logger

        # Empfangene Nachrichten zum Anzeigen des Fortschritts
        self.received_count = 0

        # Timeout
        self._shutdown_event = asyncio.Event()
        self._shutdown_timer = None

    @abc.abstractmethod
    async def connect(self):
        """Verbindung zum Broker herstellen"""
        raise NotImplementedError

    @abc.abstractmethod
    async def subscribe(self):
        """Abonniert das Topic/Subject"""
        raise NotImplementedError

    @abc.abstractmethod
    async def shutdown(self):
        """Schließt alle Verbindungen und beendet Client"""
        raise NotImplementedError

    def get_tls_context(self):
        ctx = ssl.create_default_context(purpose=ssl.Purpose.SERVER_AUTH)
        ctx.load_verify_locations("/app/certs/ca.crt")
        return ctx

    async def start_shutdown_timer(self):
        """Shutdown-Timer (zurück)setzen"""
        loop = asyncio.get_running_loop()

        # Abbrechen, falls Timer existiert
        if self._shutdown_timer:
            self._shutdown_timer.cancel()

        # Neuer Timer
        self._shutdown_timer = loop.call_later(
            self.config.timeout_seconds, lambda: self._shutdown_event.set()
        )

    async def handle_payload(self, raw_payload: bytes):
        """Verarbeitung des Payloads"""
        receive_time = time.time_ns()

        try:
            # Nachricht dekodieren
            payload_str = raw_payload.decode("utf-8")
            payload = json.loads(payload_str)

            # Metriken auslesen und berechnen
            message_id = payload["message_id"]
            send_time = payload["timestamp"]
            latency_ns = receive_time - send_time

            # Metriken in CSV schreiben
            self.logger.write_row(
                {
                    "subscriber_id": self.config.client_id,
                    "message_id": message_id,
                    "subscriber_recv_ts_ns": receive_time,
                    "latency_ns": latency_ns,
                }
            )

            # Fortschrittsanzeige
            self.received_count += 1
            if self.received_count % 100 == 0:
                print(f"Empfangen: {self.received_count}")

        except Exception as e:
            print(f"Fehler beim Verarbeiten der Nachricht: {e}")
        finally:
            await self.start_shutdown_timer()

    async def run(self):
        await self.connect()
        await self.subscribe()

        await self.start_shutdown_timer()
        await self._shutdown_event.wait()

        await self.shutdown()
