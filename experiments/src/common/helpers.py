import asyncio
import csv
import json
import os
import time
from pathlib import Path
from typing import Dict, List


class CSVLogger:
    """Klasse, die Methoden für das Generieren einheitlicher CSV-Dateien bereitstellt"""

    def __init__(
        self,
        base_dir: str,
        filename: str,
        columns: List[str] = [
            "publisher_id",
            "subscriber_id",
            "message_id",
            "sequence_no",
            "message_size",
            "publish_ts_ns",
            "subscriber_recv_ts_ns",
            "latency_ns",
        ],
    ):
        self.filepath = Path(base_dir) / f"{filename}.csv"
        self.filepath.parent.mkdir(parents=True, exist_ok=True)

        # Datei öffnen
        self.file = open(self.filepath, mode="a", newline="")
        self.writer = csv.DictWriter(self.file, fieldnames=columns)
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


def serialize(msg: Dict):
    """Serialisiert einen Datensatz (Dictionary) zu bytes"""
    return json.dumps(
        msg, separators=(",", ":"), sort_keys=True, ensure_ascii=True
    ).encode("utf-8")


def create_message_with_size(data: Dict, target_size: int) -> Dict:
    """Erstellt aus einem Datensatz (Dictionary) eine bytes-Nachricht mit gesetzter Größe (target_size)"""
    # Größe der Basisdaten bestimmen
    base = serialize(data)
    base_size = len(base)
    if base_size == target_size:
        return data
    elif base_size > target_size:
        raise ValueError("Zielgröße kleiner als Basisdaten")

    output = data.copy()

    # Overhead mit leerem Key "padding" berechnen
    output["padding"] = ""
    with_padding_key = serialize(output)
    with_padding_key_size = len(with_padding_key)

    # Benötigter Overhead
    remaining = target_size - with_padding_key_size
    if remaining < 0:
        raise ValueError("Zielgröße zu klein für Daten inkl. Padding-Key")

    # Benötigten Overhead ergänzen
    output["padding"] = "x" * remaining
    return output


async def wait_for_experiment_start():
    start = float(os.getenv("EXPERIMENT_START", "0"))
    now = time.time()
    delay = start - now
    print(f"Waiting {delay}s")
    if delay > 0:
        await asyncio.sleep(delay)
