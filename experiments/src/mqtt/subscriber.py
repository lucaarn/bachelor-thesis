import json
import os
import threading
import time

from paho.mqtt import client, enums

from common.config import BrokerConfig, SubscriberConfig
from common.data_logger import CSVLogger


class MQTTSubscriber:
    def __init__(self):
        # Konfigurationen laden
        self.broker_config = BrokerConfig.from_env(default_port=1883)
        self.config = SubscriberConfig.from_env(
            topic_env="MQTT_TOPIC", default_topic="test/latency"
        )

        # MQTT-spezifische Konfiguration
        self.qos = int(os.getenv("QOS_LEVEL", 1))

        # MQTT Client
        self.client = client.Client(
            callback_api_version=enums.CallbackAPIVersion.VERSION2,
            client_id=self.config.client_id,
        )
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect
        self.connected = False

        # Metriken
        self.received_messages = []
        self.received_count = 0
        self.start_time = None

        # Logger
        self.logger = CSVLogger(
            base_dir="/app/results",
            client_id=self.config.client_id,
        )

        # Timeout
        self.last_message_time = None
        self.timeout_seconds = int(os.getenv("SUBSCRIBER_TIMEOUT", 5))
        self.shutdown_timer = None

    def on_connect(self, client, userdata, connect_flags, reason_code, properties):
        if reason_code == 0:
            self.connected = True
            self.client.subscribe(self.config.topic, qos=self.qos)
        else:
            print(f"Connection failed with code {reason_code}")

    def on_message(self, client, userdata, message):
        receive_time = time.time_ns()

        if self.start_time is None:
            self.start_time = receive_time

        try:
            # Nachricht dekodieren
            payload = json.loads(message.payload.decode("utf-8"))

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
            self.reset_shutdown_timer()

    def reset_shutdown_timer(self):
        """Setzt bei Empfang einer Nachricht Shutdown-Timer zurück"""
        if self.shutdown_timer:
            self.shutdown_timer.cancel()

        self.shutdown_timer = threading.Timer(self.timeout_seconds, self.shutdown)
        self.shutdown_timer.start()

    def shutdown(self):
        """Schließt Verbindungen nach Timeout"""
        self.client.disconnect()
        self.logger.close()

    def on_disconnect(
        self, client, userdata, disconnect_flags, reason_code, properties
    ):
        self.connected = False

    def run(self):
        try:
            # Verbindung aufbauen
            self.client.connect(self.broker_config.host, self.broker_config.port)
            self.client.loop_forever()
        except Exception as e:
            print(f"Error: {e}")
        finally:
            self.client.disconnect()


if __name__ == "__main__":
    subscriber = MQTTSubscriber()
    subscriber.run()
