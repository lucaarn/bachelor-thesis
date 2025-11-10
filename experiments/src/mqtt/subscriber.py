import json
import os
import statistics
import time
from datetime import datetime
from pathlib import Path

from paho.mqtt import client, enums


class MQTTSubscriber:
    def __init__(self):
        # Umgebungsvariablen abrufen
        self.broker_host = os.getenv("BROKER_HOST", "localhost")
        self.broker_port = int(os.getenv("BROKER_PORT", 1883))
        self.topic = os.getenv("TOPIC", "test")
        self.message_size = int(os.getenv("MESSAGE_SIZE", 100))
        self.message_count = int(os.getenv("MESSAGE_COUNT", 1000))
        self.publish_rate = int(os.getenv("PUBLISH_RATE", 10))
        self.qos = int(os.getenv("QOS_LEVEL", 1))
        self.experiment_name = os.getenv("EXPERIMENT_NAME", "test")

        # MQTT Client
        self.client_id = f"subscriber_{datetime.now().timestamp()}"
        self.client = client.Client(
            callback_api_version=enums.CallbackAPIVersion.VERSION2,
            client_id=self.client_id,
        )
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect

        # Metriken
        self.connected = False
        self.received_messages = []
        self.received_count = 0
        self.start_time = None

    def on_connect(self, client, userdata, connect_flags, reason_code, properties):
        if reason_code == 0:
            self.connected = True
            self.client.subscribe(self.topic, qos=self.qos)
        else:
            print(f"Connection failed with code {reason_code}")

    def on_message(self, client, userdata, message):
        receive_time = time.time()

        if self.start_time is None:
            self.start_time = receive_time

        try:
            # Nachricht dekodieren
            payload = json.loads(message.payload.decode("utf-8"))

            # Metriken berechnen
            sequence = payload["sequence"]
            publisher_id = payload["publisher_id"]
            send_time = payload["timestamp"]
            latency_ms = (receive_time - send_time) * 1000

            # Metriken speichern
            metric = {
                "sequence": sequence,
                "publisher_id": publisher_id,
                "subscriber_id": self.client_id,
                "timestamp_sent": send_time,
                "timestamp_received": receive_time,
                "latency_ms": latency_ms,
            }
            self.received_messages.append(metric)
            self.received_count += 1

            # Prüfung ob alle Nachrichten empfangen
            if self.received_count >= self.message_count:
                self.save_results()
                # Verbindung schließen
                self.client.disconnect()

        except Exception as e:
            print(f"Error while processing the message: {e}")

    def on_disconnect(
        self, client, userdata, disconnect_flags, reason_code, properties
    ):
        self.connected = False

    def save_results(self):
        """Testergebnis in Ordner als meta.json (Metadaten) und results.csv (Metriken pro Nachricht) speichern"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Verzeichnis anlegen
        results_dir = Path(f"/app/results/mqtt/{self.experiment_name}/{timestamp}")
        results_dir.mkdir(parents=True, exist_ok=True)

        # Jitter berechnen
        latencies = [m["latency_ms"] for m in self.received_messages]
        jitter = statistics.stdev(latencies) if len(latencies) > 1 else 0.0

        # Metadaten speichern
        filepath_meta = results_dir / "meta.json"
        metadata = {
            "experiment": self.experiment_name,
            "protocol": "mqtt",
            "configuration": {
                "broker": f"{self.broker_host}:{self.broker_port}",
                "topic": self.topic,
                "qos": self.qos,
                "message_size": self.message_size,
                "publish_rate": self.publish_rate,
                "expected_messages": self.message_count,
                "received_messages": self.received_count,
                "packet_loss": (self.message_count - self.received_count)
                / self.message_count
                * 100,
                "jitter": jitter,
            },
        }
        with open(filepath_meta, "w") as f:
            json.dump(metadata, f, indent=2)

    def run(self):
        try:
            # Verbindung aufbauen
            self.client.connect(self.broker_host, self.broker_port)
            self.client.loop_forever()

        except KeyboardInterrupt:
            if self.received_messages:
                self.save_results()
        except Exception as e:
            print(f"Error: {e}")
        finally:
            self.client.disconnect()


if __name__ == "__main__":
    subscriber = MQTTSubscriber()
    subscriber.run()
