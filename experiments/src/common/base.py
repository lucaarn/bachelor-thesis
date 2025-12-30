import abc
import asyncio
import json
import ssl
import time
from typing import Callable, Dict

from common.config import PublisherConfig, SubscriberConfig
from common.helpers import CSVLogger, serialize, wait_for_experiment_start


class BasePublisher(abc.ABC):
    def __init__(
        self,
        config: PublisherConfig,
        logger: CSVLogger,
        message_factory: Callable[[Dict, int], Dict],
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

    async def publish_at_time(self, target_time, sequence_no, payload_template):
        payload = payload_template.copy()
        message_id = f"{self.config.client_id}_{sequence_no:06}"
        payload["message_id"] = message_id

        # Bis zum Zielzeitpunkt warten
        current_time = time.time()
        sleep_duration = target_time - current_time
        if sleep_duration > 0:
            await asyncio.sleep(sleep_duration)

        timestamp = time.time_ns()
        payload["timestamp"] = timestamp

        await self.send_message(serialize(payload))

        # Metriken in CSV schreiben
        self.logger.write_row(
            {
                "publisher_id": self.config.client_id,
                "message_id": message_id,
                "sequence_no": sequence_no,
                "message_size": self.config.message_size,
                "publish_ts_ns": timestamp,
            }
        )

    async def publish_loop(self):
        interval = 1.0 / self.config.publish_rate
        payload_template = self.message_factory(
            {
                "message_id": f"{self.config.client_id}_000000",
                "timestamp": time.time_ns(),
            },
            self.config.message_size,
        )

        start_time = time.time()
        tasks = []

        for i in range(self.config.message_count):
            # Zielzeitpunkt für Nachricht
            target_time = start_time + (i * interval)

            # Task für Nachricht erstellen
            task = asyncio.create_task(
                self.publish_at_time(target_time, i, payload_template)
            )
            tasks.append(task)

        # Auf alle Tasks warten
        await asyncio.gather(*tasks)

        # Auf Ankunft aller Nachricht vor Schließen der Verbindung warten
        await asyncio.sleep(2)

    async def run(self):
        try:
            await self.connect()
            await wait_for_experiment_start()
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

        await wait_for_experiment_start()
        await self.start_shutdown_timer()
        await self._shutdown_event.wait()

        await self.shutdown()
