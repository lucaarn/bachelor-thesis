import asyncio
import json
import time
from typing import Dict

import docker
from docker.models.containers import Container

from common.helpers import CSVLogger


class Stats:
    def __init__(self):
        self.interval = 0.1
        self.client = docker.from_env()
        self.loggers: Dict[str, CSVLogger] = {}
        self.running = True

        self.columns = [
            "timestamp_ns",
            "cpu_percent",
            "memory_mb",
            "memory_percent",
            "net_rx_mb",
            "net_tx_mb",
        ]

    def _get_logger(self, container_name: str) -> CSVLogger:
        """Gibt Logger für Container zurück"""
        if container_name not in self.loggers:
            self.loggers[container_name] = CSVLogger(
                base_dir="/app/results/stats",
                filename=container_name,
                columns=self.columns,
            )
        return self.loggers[container_name]

    def _parse_stats(self, stats: dict) -> dict:
        """Extrahiert Metriken"""
        # CPU
        cpu_delta = (
            stats["cpu_stats"]["cpu_usage"]["total_usage"]
            - stats["precpu_stats"]["cpu_usage"]["total_usage"]
        )
        system_delta = (
            stats["cpu_stats"]["system_cpu_usage"]
            - stats["precpu_stats"]["system_cpu_usage"]
        )
        cpu_count = stats["cpu_stats"]["online_cpus"]

        cpu_percent = 0.0
        if system_delta > 0 and cpu_delta > 0:
            cpu_percent = (cpu_delta / system_delta) * cpu_count * 100.0

        # Memory
        mem_usage = stats["memory_stats"]["usage"]
        mem_limit = stats["memory_stats"]["limit"]

        # Network
        networks = stats.get("networks", {})
        net_rx = sum(n["rx_bytes"] for n in networks.values())
        net_tx = sum(n["tx_bytes"] for n in networks.values())

        return {
            "cpu_percent": round(cpu_percent, 2),
            "memory_mb": round(mem_usage / (1024 * 1024), 2),
            "memory_percent": round((mem_usage / mem_limit) * 100, 2),
            "net_rx_mb": round(net_rx / (1024 * 1024), 2),
            "net_tx_mb": round(net_tx / (1024 * 1024), 2),
        }

    async def _collect_container_stats(self, container: Container):
        """Sammelt Container-Metriken"""
        name = container.name

        try:
            # Stream starten
            stream = container.stats(stream=True, decode=False)
            next(stream)

            last_time = 0

            for raw_data in stream:
                if not self.running:
                    break

                # Abfragen limitieren
                now = time.time()
                if now - last_time < self.interval:
                    continue
                last_time = now

                # Metriken parsen
                stats = json.loads(raw_data.decode("utf-8"))
                parsed = self._parse_stats(stats)

                # Speichern
                if name:
                    logger = self._get_logger(name)
                    logger.write_row(
                        {
                            "timestamp_ns": time.time_ns(),
                            **parsed,
                        }
                    )

                await asyncio.sleep(0)

        except Exception as e:
            if self.running:
                print(f"Error für Container {name}: {e}")

    async def _monitor_containers(self) -> None:
        """Überwacht Container und startet/stoppt Tracking"""
        tasks: Dict[str, asyncio.Task] = {}
        publisher_seen = False

        while self.running:
            try:
                # Alle Container holen
                containers = {
                    c.name: c
                    for c in self.client.containers.list(
                        filters={"name": ["mqtt", "nats"]}
                    )
                }

                # Neue Container tracken
                for name, container in containers.items():
                    if name not in tasks:
                        task = asyncio.create_task(
                            self._collect_container_stats(container)
                        )
                        tasks[name] = task

                # Prüfe ob Publisher noch laufen
                publishers_running = any("publisher" in n for n in containers.keys())

                if publishers_running:
                    publisher_seen = True

                if publisher_seen and not publishers_running:
                    self.running = False
                    break

            except Exception as e:
                print(f"Fehler: {e}")

            await asyncio.sleep(0.5)

        # Tasks beenden
        for task in tasks.values():
            task.cancel()
        await asyncio.gather(*tasks.values(), return_exceptions=True)

    async def run(self) -> None:
        try:
            await self._monitor_containers()
        except KeyboardInterrupt:
            self.running = False
        finally:
            for logger in self.loggers.values():
                logger.close()


async def main():
    stats = Stats()
    await stats.run()


if __name__ == "__main__":
    asyncio.run(main())
