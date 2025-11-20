import csv
import json
import os
from pathlib import Path
from typing import Dict, List

# Spalten der generierten CSV-Datei pro Publisher/Subscriber
CSV_COLUMNS: List[str] = [
    "publisher_id",
    "subscriber_id",
    "message_id",
    "sequence_no",
    "message_size",
    "publish_ts_ns",
    "subscriber_recv_ts_ns",
    "latency_ns",
]


class CSVLogger:
    """Klasse, die Methoden für das Generieren einheitlicher CSV-Dateien bereitstellt"""

    def __init__(self, base_dir: str, client_id: str):
        self.filepath = Path(base_dir) / f"{client_id}.csv"
        self.filepath.parent.mkdir(parents=True, exist_ok=True)

        # Datei öffnen
        self.file = open(self.filepath, mode="w", newline="")
        self.writer = csv.DictWriter(self.file, fieldnames=CSV_COLUMNS)
        self.writer.writeheader()

    def write_row(self, data: Dict):
        """Schreibt die Daten eines Dictionaries als Zeile in die Datei"""
        self.writer.writerow(data)

    def close(self):
        """
        Schließt die Verbindung und persistiert den Inhalt
        - Python-Puffer leeren
        - OS-Puffer auf Platte schreiben
        - Handle schließen
        """
        self.file.flush()
        os.fsync(self.file.fileno())
        self.file.close()


def create_message_with_size(data: Dict, target_size: int) -> bytes:
    """Erstellt aus einem Datensatz (Dictionary) eine bytes-Nachricht mit gesetzter Größe (target_size)"""

    def serialize(msg):
        return json.dumps(msg, separators=(",", ":"), sort_keys=True, ensure_ascii=True)

    # Größe der Basisdaten bestimmen
    base = serialize(data)
    base_size = len(base.encode("utf-8"))
    if base_size == target_size:
        return base.encode("utf-8")
    if base_size > target_size:
        raise ValueError("Zielgröße kleiner als Basisdaten")

    work = dict(data)

    # Overhead mit leerem Key
    work["padding"] = ""
    with_padding = serialize(work)
    with_padding_size = len(with_padding.encode("utf-8"))

    # Benötigter Overhead
    remaining = target_size - with_padding_size
    if remaining < 0:
        raise ValueError("Zielgröße zu klein für Padding-Key")

    # Benötigten Overhead ergänzen
    work["padding"] = "x" * remaining
    return serialize(work).encode("utf-8")
