import json
import os
import time
from datetime import datetime

from paho.mqtt import client, enums


class MQTTPublisher:
    def __init__(self):
        # Umgebungsvariablen abrufen
        self.broker_host = os.getenv("BROKER_HOST", "localhost")
        self.broker_port = int(os.getenv("BROKER_PORT", 1883))
        self.topic = os.getenv("TOPIC", "test/latency")
        self.message_size = int(os.getenv("MESSAGE_SIZE", 100))
        self.message_count = int(os.getenv("MESSAGE_COUNT", 1000))
        self.publish_rate = int(os.getenv("PUBLISH_RATE", 10))
        self.qos = int(os.getenv("QOS_LEVEL", 1))
        self.retain = os.getenv("RETAIN_MESSAGES", "false").lower() == "true"
        self.experiment_name = os.getenv("EXPERIMENT_NAME", "test")

        # MQTT Client
        self.client_id = f"publisher_{datetime.now().timestamp()}"
        self.client = client.Client(
            callback_api_version=enums.CallbackAPIVersion.VERSION2,
            client_id=self.client_id,
        )
        self.client.on_connect = self.on_connect
        self.client.on_publish = self.on_publish
        self.client.on_disconnect = self.on_disconnect

        # Metriken
        self.connected = False
        self.published_count = 0

    def on_connect(self, client, userdata, connect_flags, reason_code, properties):
        if reason_code == 0:
            self.connected = True
        else:
            print(f"Connection failed with code {reason_code}")

    def on_publish(self, client, userdata, mid, reason_code, properties):
        self.published_count += 1

    def on_disconnect(
        self, client, userdata, disconnect_flags, reason_code, properties
    ):
        self.connected = False

    def create_message(self, sequence_number):
        """Erstellt Nachricht mit Sequenznummer, Zeitstempel und Payload"""
        # Basis-Daten
        message_data = {
            "sequence": sequence_number,
            "publisher_id": self.client_id,
            "timestamp": time.time(),
        }

        # JSON serialisieren
        base_message = json.dumps(message_data)

        # Auffüllen auf gewünschte Größe
        current_size = len(base_message.encode("utf-8"))
        if current_size < self.message_size:
            padding_size = self.message_size - current_size
            message_data["padding"] = "x" * padding_size

        return json.dumps(message_data)

    def run(self):
        try:
            # Verbindung aufbauen
            self.client.connect(self.broker_host, self.broker_port)
            self.client.loop_start()

            # Auf Verbindung warten
            timeout = 10
            start = time.time()
            while not self.connected and (time.time() - start) < timeout:
                time.sleep(0.1)

            if not self.connected:
                return

            # Nachricht senden
            interval = 1.0 / self.publish_rate

            for i in range(self.message_count):
                message = self.create_message(i)
                # Nachricht publishen
                self.client.publish(
                    topic=self.topic, payload=message, qos=self.qos, retain=self.retain
                )

                time.sleep(interval)

            # Auf Ankunft aller Nachrichten vor Schließen der Verbindung warten
            time.sleep(2)

        except Exception as e:
            print(f"Error: {e}")
        finally:
            self.client.loop_stop()
            self.client.disconnect()


if __name__ == "__main__":
    publisher = MQTTPublisher()
    publisher.run()
