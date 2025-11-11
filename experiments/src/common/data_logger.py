import csv
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List

CSV_COLUMNS: List[str] = [
    "publisher_id",
    "subscriber_id",
    "message_id",
    "topic",
    "qos",
    "retain",
    "sequence_no",
    "message_size",
    "publish_ts_ms",
    "subscriber_recv_ts_ms",
    "latency_ms",
]


class CSVLogger:
    def __init__(
        self, base_dir: str, protocol: str, experiment_name: str, client_id: str
    ):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        self.filepath = (
            Path(base_dir) / protocol / experiment_name / timestamp / f"{client_id}.csv"
        )
        self.filepath.parent.mkdir(parents=True, exist_ok=True)

        # Datei öffnen
        self.file = open(self.filepath, mode="w", newline="")
        self.writer = csv.DictWriter(self.file, fieldnames=CSV_COLUMNS)
        self.writer.writeheader()

    def write_row(self, data: Dict):
        self.writer.writerow(data)

    def close(self):
        self.file.flush()
        os.fsync(self.file.fileno())
        self.file.close()
