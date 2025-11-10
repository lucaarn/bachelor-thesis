import json
import os
import time
from datetime import datetime
from pathlib import Path

from paho.mqtt import client, enums


class MQTTSubscriber:
    def __init__(self):
        # Umgebungsvariablen abrufen
        self.broker_host = os.getenv("BROKER_HOST", "localhost")
        self.broker_port = int(os.getenv("BROKER_PORT", 1883))
        self.topic = os.getenv("TOPIC", "test/latency")
        self.message_count = int(os.getenv("MESSAGE_COUNT", 1000))
        self.qos = int(os.getenv("QOS_LEVEL", 1))
        self.experiment_name = os.getenv("EXPERIMENT_NAME", "test")

        # MQTT Client
        self.client = client.Client(
            callback_api_version=enums.CallbackAPIVersion.VERSION2,
            client_id=f"subscriber_{datetime.now().timestamp()}",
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
            send_time = payload["timestamp"]
            sequence = payload["sequence"]
            latency_ms = (receive_time - send_time) * 1000

            # Metriken speichern
            metric = {
                "sequence": sequence,
                "timestamp_sent": send_time,
                "timestamp_received": receive_time,
                "latency_ms": latency_ms,
                "message_size": len(message.payload),
                "topic": message.topic,
                "qos": message.qos,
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
        """Ergebnisse als JSON speichern"""
        results_dir = Path("/app/results")
        results_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"mqtt_{self.experiment_name}_{timestamp}.json"
        filepath = results_dir / filename

        results = {
            "experiment": self.experiment_name,
            "protocol": "mqtt",
            "configuration": {
                "broker": f"{self.broker_host}:{self.broker_port}",
                "topic": self.topic,
                "qos": self.qos,
                "expected_messages": self.message_count,
                "received_messages": self.received_count,
            },
            "metrics": self.received_messages,
        }

        with open(filepath, "w") as f:
            json.dump(results, f, indent=2)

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
