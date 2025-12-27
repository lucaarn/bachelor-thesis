from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd


class Analyzer:
    """Klasse zur Verarbeitung aller Daten"""

    def __init__(self, results_path: str):
        self.base_path = Path(results_path)

    def load_scenario_data(self, protocol: str, scenario: str) -> Dict:
        """Lädt alle Daten eines Szenarios über alle Durchläufe"""
        scenario_path = self.base_path / protocol / scenario

        all_subscribers = []
        all_publishers = []
        all_resources = []

        # Alle Durchläufe
        for run_dir in sorted(scenario_path.glob("*")):
            run_id = run_dir.name

            # Subscriber CSVs laden
            for sub_file in run_dir.glob("subscriber_*.csv"):
                df = pd.read_csv(sub_file)
                df["run_id"] = run_id
                df["protocol"] = protocol
                df["scenario"] = scenario
                all_subscribers.append(df)

            # Publisher CSVs laden
            for pub_file in run_dir.glob("publisher_*.csv"):
                df = pd.read_csv(pub_file)
                df["run_id"] = run_id
                df["protocol"] = protocol
                df["scenario"] = scenario
                all_publishers.append(df)

            # Resource CSVs laden
            resources_path = run_dir / "resources"
            for res_file in resources_path.glob("*.csv"):
                df = pd.read_csv(res_file)
                df["run_id"] = run_id
                df["protocol"] = protocol
                df["scenario"] = scenario
                # Rolle aus Dateinamen extrahieren
                if "broker" in res_file.stem:
                    df["role"] = "broker"
                elif "publisher" in res_file.stem:
                    df["role"] = "publisher"
                    df["container_id"] = res_file.stem
                elif "subscriber" in res_file.stem:
                    df["role"] = "subscriber"
                    df["container_id"] = res_file.stem
                all_resources.append(df)

        return {
            "subscribers": pd.concat(all_subscribers, ignore_index=True)
            if all_subscribers
            else pd.DataFrame(),
            "publishers": pd.concat(all_publishers, ignore_index=True)
            if all_publishers
            else pd.DataFrame(),
            "resources": pd.concat(all_resources, ignore_index=True)
            if all_resources
            else pd.DataFrame(),
        }

    def calculate_latency_metrics(self, df_subscribers: pd.DataFrame) -> pd.DataFrame:
        """Berechnet Latenz-Metriken aus Subscriber-Daten"""
        if df_subscribers.empty:
            return pd.DataFrame()

        df = df_subscribers.copy()
        df["latency_ms"] = df["latency_ns"] / 1_000_000

        # Gruppierung nach run_id, protocol, scenario und subscriber
        metrics_per_subscriber = (
            df.groupby(["protocol", "scenario", "run_id", "subscriber_id"])
            .agg(
                {
                    "latency_ms": [
                        "mean",
                        "std",
                        "median",
                        "min",
                        "max",
                        lambda x: np.percentile(x, 95),
                        lambda x: np.percentile(x, 99),
                    ],
                    "message_id": "count",
                }
            )
            .reset_index()
        )

        metrics_per_subscriber.columns = [
            "protocol",
            "scenario",
            "run_id",
            "subscriber_id",
            "latency_mean",
            "latency_std",
            "latency_median",
            "latency_min",
            "latency_max",
            "latency_p95",
            "latency_p99",
            "messages_received",
        ]

        # Jitter als Standardabweichung der Latenz
        metrics_per_subscriber["jitter_ms"] = metrics_per_subscriber["latency_std"]

        return metrics_per_subscriber


analyzer = Analyzer("results/")

subs = analyzer.load_scenario_data("mqtt", "00_baseline")["subscribers"]
print(analyzer.calculate_latency_metrics(subs))
