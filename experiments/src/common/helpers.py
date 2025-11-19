import json
from typing import Dict


def create_message_with_size(data: Dict, target_size: int) -> bytes:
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
