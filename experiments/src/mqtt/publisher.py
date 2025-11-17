import os
import time
from datetime import datetime

from paho.mqtt import client, enums

from common.data_logger import CSVLogger
from common.message import create_message_with_size


class MQTTPublisher:
    def __init__(self):
        # Umgebungsvariablen abrufen
        self.broker_host = os.getenv("BROKER_HOST", "localhost")
        self.broker_port = int(os.getenv("BROKER_PORT", 1883))
        self.topic = os.getenv("MQTT_TOPIC", "test/latency")
        self.message_size = int(os.getenv("MESSAGE_SIZE", 100))
        self.message_count = int(os.getenv("MESSAGE_COUNT", 1000))
        self.publish_rate = int(os.getenv("PUBLISH_RATE", 10))
        self.qos = int(os.getenv("QOS_LEVEL", 1))
        self.retain = os.getenv("RETAIN_MESSAGES", "false").lower() == "true"

        # MQTT Client
        self.client_id = (
            f"publisher_{os.getenv('HOSTNAME', datetime.now().timestamp())}"
        )
        self.client = client.Client(
            callback_api_version=enums.CallbackAPIVersion.VERSION2,
            client_id=self.client_id,
        )
        self.client.on_connect = self.on_connect
        self.client.on_publish = self.on_publish
        self.client.on_disconnect = self.on_disconnect
        self.connected = False

        # Metriken
        self.published_count = 0

        # Logger
        self.logger = CSVLogger(
            base_dir="/app/results",
            client_id=self.client_id,
        )

    def on_connect(self, client, userdata, connect_flags, reason_code, properties):
        if reason_code == 0:
            self.connected = True
        else:
            print(f"Connection failed with code {reason_code}")

    def on_publish(self, client, userdata, mid, reason_code, properties):
        self.published_count += 1

        # Fortschritt
        if self.published_count % 100 == 0:
            print(f"Gesendet: {self.published_count}")

    def on_disconnect(
        self, client, userdata, disconnect_flags, reason_code, properties
    ):
        self.connected = False

    def run(self):
        try:
            # Verbindung aufbauen
            self.client.connect(self.broker_host, self.broker_port)
            self.client.loop_start()

            # Auf Verbindung warten
            timeout = 10
            start = time.time_ns()
            while not self.connected and (time.time_ns() - start) < timeout:
                time.sleep(0.1)

            if not self.connected:
                return

            # Nachricht senden
            interval = 1.0 / self.publish_rate

            for i in range(self.message_count):
                # Inhalt generieren und serialisieren
                timestamp = time.time_ns()
                message_id = f"{self.client_id}_{i}"
                message_data = {
                    "message_id": message_id,
                    "timestamp": timestamp,
                }
                message = create_message_with_size(message_data, self.message_size)

                # Nachricht publishen
                self.client.publish(
                    topic=self.topic,
                    payload=message,
                    qos=self.qos,
                    retain=self.retain,
                )

                # Metriken in CSV speichern
                metric = {
                    "publisher_id": self.client_id,
                    "message_id": message_id,
                    "sequence_no": i,
                    "message_size": self.message_size,
                    "publish_ts_ns": timestamp,
                }
                self.logger.write_row(metric)

                time.sleep(interval)

            # Auf Ankunft aller Nachrichten vor Schließen der Verbindung warten
            time.sleep(2)

        except Exception as e:
            print(f"Error: {e}")
        finally:
            self.client.loop_stop()
            self.client.disconnect()
            self.logger.close()


if __name__ == "__main__":
    publisher = MQTTPublisher()
    publisher.run()
