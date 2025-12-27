from pathlib import Path
from typing import Dict, List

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

    def calculate_packet_loss(
        self, df_publishers: pd.DataFrame, df_subscribers: pd.DataFrame
    ) -> pd.DataFrame:
        """Berechnet Paketverlust durch Vergleich gesendeter und empfangener Nachrichten"""
        if df_publishers.empty or df_subscribers.empty:
            return pd.DataFrame()

        results = []

        # Gruppierung nach run_id, protocol und scenario
        for (protocol, scenario, run_id), group_data in df_publishers.groupby(
            ["protocol", "scenario", "run_id"]
        ):
            # Alle gesendeten message_ids
            sent_messages = set(group_data["message_id"].unique())
            total_sent = len(sent_messages)

            # Subscriber-Daten für Run
            sub_data = df_subscribers[
                (df_subscribers["protocol"] == protocol)
                & (df_subscribers["scenario"] == scenario)
                & (df_subscribers["run_id"] == run_id)
            ]

            # Anzahl Subscriber in Run
            num_subscribers = sub_data["subscriber_id"].nunique()

            # Erwartete Gesamtzahl (sent * subscribers)
            expected_total_receives = total_sent * num_subscribers

            # Tatsächlich empfangene Nachrichten
            actual_receives = len(sub_data)

            # Empfangene einzigartige message_ids
            received_messages = set(sub_data["message_id"].unique())

            # Nachrichten, die komplett verloren gingen (kein Subscriber)
            completely_lost = sent_messages - received_messages

            # Packet Loss berechnen
            # Basierend auf erwarteten Gesamtempfängen
            packet_loss_total = (
                (expected_total_receives - actual_receives)
                / expected_total_receives
                * 100
            )

            # Basierend auf komplett verlorenen Nachrichten
            packet_loss_complete = len(completely_lost) / total_sent * 100

            # Pro Subscriber analysieren
            for subscriber_id in sub_data["subscriber_id"].unique():
                sub_specific = sub_data[sub_data["subscriber_id"] == subscriber_id]
                received_by_sub = set(sub_specific["message_id"].unique())
                missed_by_sub = sent_messages - received_by_sub
                loss_rate_sub = len(missed_by_sub) / total_sent * 100

                results.append(
                    {
                        "protocol": protocol,
                        "scenario": scenario,
                        "run_id": run_id,
                        "subscriber_id": subscriber_id,
                        "messages_sent": total_sent,
                        "messages_received": len(received_by_sub),
                        "messages_lost": len(missed_by_sub),
                        "packet_loss_percent": loss_rate_sub,
                    }
                )

        return pd.DataFrame(results)

    def calculate_throughput(self, df_subscribers: pd.DataFrame) -> pd.DataFrame:
        """Berechnet Durchsatz in Nachrichten pro Sekunde"""
        if df_subscribers.empty:
            return pd.DataFrame()

        df = df_subscribers.copy()

        results = []

        for (protocol, scenario, run_id, subscriber_id), group in df.groupby(
            ["protocol", "scenario", "run_id", "subscriber_id"]
        ):
            # Zeitspanne des Experiments in Sekunden
            start_time = group["subscriber_recv_ts_ns"].min()
            end_time = group["subscriber_recv_ts_ns"].max()
            duration_s = (end_time - start_time) / 1_000_000_000

            if duration_s > 0:
                messages_count = len(group)
                throughput = messages_count / duration_s

                results.append(
                    {
                        "protocol": protocol,
                        "scenario": scenario,
                        "run_id": run_id,
                        "subscriber_file": subscriber_id,
                        "duration_s": duration_s,
                        "messages_received": messages_count,
                        "throughput_msg_per_s": throughput,
                    }
                )

        return pd.DataFrame(results)

    def aggregate_across_runs(
        self, df_metrics: pd.DataFrame, metric_cols: List[str]
    ) -> pd.DataFrame:
        """Aggregiert Metriken über mehrere Durchläufe"""
        if df_metrics.empty:
            return pd.DataFrame()

        # Gruppierung ohne run_id
        group_cols = [
            col
            for col in ["protocol", "scenario", "subscriber_id"]
            if col in df_metrics.columns
        ]

        agg_dict = {}
        for col in metric_cols:
            if col in df_metrics.columns:
                agg_dict[col] = ["mean", "std", "min", "max"]

        aggregated = df_metrics.groupby(group_cols).agg(agg_dict).reset_index()
        aggregated.columns = [
            "_".join(col).strip("_") if col[1] else col[0]
            for col in aggregated.columns.values
        ]

        return aggregated

    def analyze_complete_scenario(self, protocol: str, scenario: str) -> Dict:
        """Vollständige Analyse eines Szenarios"""
        # Daten laden
        data = self.load_scenario_data(protocol, scenario)

        # Metriken berechnen
        latency_metrics = self.calculate_latency_metrics(data["subscribers"])
        packet_loss = self.calculate_packet_loss(
            data["publishers"], data["subscribers"]
        )
        throughput = self.calculate_throughput(data["subscribers"])

        return {
            "latency": latency_metrics,
            "packet_loss": packet_loss,
            "throughput": throughput,
            "raw_subscribers": data["subscribers"],
            "raw_publishers": data["publishers"],
            "resources": data["resources"],
        }


def prepare_comparison_data(analyzer: Analyzer, scenarios: List[str]) -> pd.DataFrame:
    """
    Bereitet Daten für Vergleichs-Plots vor
    """
    all_latency = []
    all_packet_loss = []
    all_throughput = []

    for scenario in scenarios:
        for protocol in ["mqtt", "nats"]:
            results = analyzer.analyze_complete_scenario(protocol, scenario)

            # Latenz-Daten sammeln
            if not results["latency"].empty:
                all_latency.append(results["latency"])

            # Paketverlust sammeln
            if not results["packet_loss"].empty:
                all_packet_loss.append(results["packet_loss"])

            # Durchsatz sammeln
            if not results["throughput"].empty:
                all_throughput.append(results["throughput"])

    return {
        "latency": pd.concat(all_latency, ignore_index=True),
        "packet_loss": pd.concat(all_packet_loss, ignore_index=True),
        "throughput": pd.concat(all_throughput, ignore_index=True),
    }


analyzer = Analyzer("results/")
scenarios = ["00_baseline"]

comparison_data = prepare_comparison_data(analyzer, scenarios)

latency_summary = analyzer.aggregate_across_runs(
    comparison_data["latency"],  # type: ignore
    metric_cols=["latency_mean", "latency_p95", "latency_p99", "jitter_ms"],
)

print(latency_summary)
