from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd


class Analyzer:
    """Klasse zur Verarbeitung aller Daten"""

    def __init__(self, results_path: str):
        self.base_path = Path(results_path)

    def load_scenario_data(
        self, protocol: str, scenario: str
    ) -> Dict[str, pd.DataFrame]:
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

                # Rolle aus Dateinamen extrahieren
                if "broker" in res_file.stem:
                    df["role"] = "broker"
                elif "publisher" in res_file.stem:
                    df["role"] = "publisher"
                elif "subscriber" in res_file.stem:
                    df["role"] = "subscriber"

                df["container_id"] = res_file.stem
                df["run_id"] = run_id
                df["protocol"] = protocol
                df["scenario"] = scenario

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
        """Berechnet Latenz-Metriken pro Protokoll & Szenario"""
        if df_subscribers.empty:
            return pd.DataFrame()

        df = df_subscribers.copy()
        df["latency_ms"] = df["latency_ns"] / 1_000_000

        metrics = (
            df.groupby(["protocol", "scenario"])
            .agg(
                latency_median=("latency_ms", "median"),
                latency_std=("latency_ms", "std"),
                latency_p95=("latency_ms", lambda x: np.percentile(x, 95)),
                latency_p99=("latency_ms", lambda x: np.percentile(x, 99)),
                latency_min=("latency_ms", "min"),
                latency_max=("latency_ms", "max"),
                samples=("latency_ms", "count"),
            )
            .reset_index()
        )

        return metrics

    def calculate_packet_loss(
        self, df_publishers: pd.DataFrame, df_subscribers: pd.DataFrame
    ) -> pd.DataFrame:
        """Berechnet Paketverlust pro Protokoll & Szenario"""
        if df_publishers.empty or df_subscribers.empty:
            return pd.DataFrame()

        results = []

        for (protocol, scenario), pub_group in df_publishers.groupby(
            ["protocol", "scenario"]
        ):
            sent_messages = set(pub_group["message_id"].unique())
            total_sent = len(sent_messages)

            sub_group = df_subscribers[
                (df_subscribers["protocol"] == protocol)
                & (df_subscribers["scenario"] == scenario)
            ]

            received_messages = set(sub_group["message_id"].unique())
            lost_messages = sent_messages - received_messages

            packet_loss_percent = (
                len(lost_messages) / total_sent * 100 if total_sent > 0 else 0.0
            )

            results.append(
                {
                    "protocol": protocol,
                    "scenario": scenario,
                    "messages_sent": total_sent,
                    "messages_lost": len(lost_messages),
                    "packet_loss_percent": packet_loss_percent,
                }
            )

        return pd.DataFrame(results)

    def calculate_throughput(self, df_subscribers: pd.DataFrame) -> pd.DataFrame:
        """Berechnet aggregierten Durchsatz pro Protokoll & Szenario"""
        if df_subscribers.empty:
            return pd.DataFrame()

        results = []

        for (protocol, scenario), group in df_subscribers.groupby(
            ["protocol", "scenario"]
        ):
            total_messages = len(group)
            total_duration_s = 0.0

            # Dauer pro Run summieren (Zeitachsen dürfen nicht vermischt werden)
            for _, run_group in group.groupby("run_id"):
                start = run_group["subscriber_recv_ts_ns"].min()
                end = run_group["subscriber_recv_ts_ns"].max()
                duration = (end - start) / 1_000_000_000
                if duration > 0:
                    total_duration_s += duration

            if total_duration_s > 0:
                throughput = total_messages / total_duration_s

                results.append(
                    {
                        "protocol": protocol,
                        "scenario": scenario,
                        "throughput_msg_per_s": throughput,
                        "messages_received": total_messages,
                        "total_duration_s": total_duration_s,
                    }
                )

        return pd.DataFrame(results)

    def calculate_resource_metrics(self, df_resources: pd.DataFrame) -> pd.DataFrame:
        """Berechnet Ressourcen-Metriken pro Protokoll, Szenario & Rolle"""
        if df_resources.empty:
            return pd.DataFrame()

        metrics = (
            df_resources.groupby(["protocol", "scenario", "role"])
            .agg(
                cpu_median=("cpu_percent", "median"),
                cpu_p95=("cpu_percent", lambda x: np.percentile(x, 95)),
                cpu_max=("cpu_percent", "max"),
                memory_median=("memory_percent", "median"),
                memory_p95=("memory_percent", lambda x: np.percentile(x, 95)),
                memory_max=("memory_percent", "max"),
            )
            .reset_index()
        )

        return metrics

    def analyze_complete_scenario(
        self, protocol: str, scenario: str
    ) -> Dict[str, pd.DataFrame]:
        """Vollständige Analyse eines Szenarios"""
        data = self.load_scenario_data(protocol, scenario)

        return {
            "latency": self.calculate_latency_metrics(data["subscribers"]),
            "packet_loss": self.calculate_packet_loss(
                data["publishers"], data["subscribers"]
            ),
            "throughput": self.calculate_throughput(data["subscribers"]),
            "resources": self.calculate_resource_metrics(data["resources"]),
            "raw_subscribers": data["subscribers"],
            "raw_publishers": data["publishers"],
            "raw_resources": data["resources"],
        }


def prepare_comparison_data(
    analyzer: Analyzer, protocols: List[str], scenarios: List[str]
) -> Dict[str, pd.DataFrame]:
    """Bereitet Vergleichsdaten für mehrere Protokoll & Szenarien vor"""
    all_latency = []
    all_packet_loss = []
    all_throughput = []
    all_resources = []
    all_raw_subscribers = []
    all_raw_resources = []

    for scenario in scenarios:
        for protocol in protocols:
            results = analyzer.analyze_complete_scenario(protocol, scenario)

            if not results["latency"].empty:
                all_latency.append(results["latency"])
            if not results["packet_loss"].empty:
                all_packet_loss.append(results["packet_loss"])
            if not results["throughput"].empty:
                all_throughput.append(results["throughput"])
            if not results["resources"].empty:
                all_resources.append(results["resources"])
            if not results["raw_subscribers"].empty:
                all_raw_subscribers.append(results["raw_subscribers"])
            if not results["raw_resources"].empty:
                all_raw_resources.append(results["raw_resources"])

    return {
        "latency": pd.concat(all_latency, ignore_index=True),
        "packet_loss": pd.concat(all_packet_loss, ignore_index=True),
        "throughput": pd.concat(all_throughput, ignore_index=True),
        "resources": pd.concat(all_resources, ignore_index=True),
        "raw_subscribers": pd.concat(all_raw_subscribers, ignore_index=True),
        "raw_resources": pd.concat(all_raw_resources, ignore_index=True),
    }


analyzer = Analyzer("results/")
protocols = ["mqtt", "nats"]
scenarios = [
    "00_baseline",
    "01_pl_mid",
    "02_pl_high",
    "03_freq_mid",
    "04_freq_high",
    "05_scale_pub",
    "06_scale_sub",
    "07_scale_both",
    "08_reliability",
]

comparison_data = prepare_comparison_data(analyzer, protocols, scenarios)
for name, df in comparison_data.items():
    df.to_parquet(f"analysis/dataframes/{name}.parquet", index=False)
    print(df)
