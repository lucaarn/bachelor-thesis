import json
import os
import threading
import time
from datetime import datetime
from pathlib import Path

from paho.mqtt import client, enums

from common.data_logger import CSVLogger


class MQTTSubscriber:
    def __init__(self):
        # Umgebungsvariablen abrufen
        self.broker_host = os.getenv("BROKER_HOST", "localhost")
        self.broker_port = int(os.getenv("BROKER_PORT", 1883))
        self.topic = os.getenv("TOPIC", "test")
        self.message_size = int(os.getenv("MESSAGE_SIZE", 100))
        self.expected_messages = int(os.getenv("SUBSCRIBER_EXPECTED_MESSAGES", 1000))
        self.publish_rate = int(os.getenv("PUBLISH_RATE", 10))
        self.qos = int(os.getenv("QOS_LEVEL", 1))
        self.experiment_name = os.getenv("EXPERIMENT_NAME", "test")

        # MQTT Client
        self.client_id = (
            f"subscriber_{os.getenv('HOSTNAME', datetime.now().timestamp())}"
        )
        self.client = client.Client(
            callback_api_version=enums.CallbackAPIVersion.VERSION2,
            client_id=self.client_id,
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
            protocol="mqtt",
            experiment_name=self.experiment_name,
            run_id=os.getenv("RUN_ID", datetime.now().strftime("%Y%m%d_%H%M")),
            client_id=self.client_id,
        )

        # Timeout
        self.last_message_time = None
        self.timeout_seconds = int(os.getenv("SUBSCRIBER_TIMEOUT", 5))
        self.shutdown_timer = None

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
            message_id = payload["message_id"]
            send_time = payload["timestamp"]
            latency_ms = (receive_time - send_time) * 1000

            # Metriken speichern
            metric = {
                "subscriber_id": self.client_id,
                "message_id": message_id,
                "topic": self.topic,
                "qos": self.qos,
                "publish_ts_ms": send_time,
                "subscriber_recv_ts_ms": receive_time,
                "latency_ms": latency_ms,
            }
            self.logger.write_row(metric)
            self.received_count += 1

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
        """Schließt Verbindung nach Timeout"""
        self.logger.close()
        self.save_results()
        self.client.disconnect()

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

        # Metadaten speichern
        filepath_meta = results_dir / "meta.json"
        metadata = {
            "subscriber_id": self.client_id,
            "experiment": self.experiment_name,
            "protocol": "mqtt",
            "configuration": {
                "broker": f"{self.broker_host}:{self.broker_port}",
                "topic": self.topic,
                "qos": self.qos,
                "message_size": self.message_size,
                "publish_rate": self.publish_rate,
                "expected_messages": self.expected_messages,
                "received_messages": self.received_count,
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
