from typing import List

import pandas as pd
import seaborn as sns
from matplotlib import pyplot as plt

# Styling
sns.set_style("whitegrid")
sns.set_context("paper", font_scale=1.2)
palette = sns.color_palette("colorblind")
sns.set_palette(palette)

plt.rcParams.update(
    {
        # Figure
        "figure.figsize": (8, 5),
        "figure.dpi": 100,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.format": "pdf",
    }
)


def filter_dataframe(df: pd.DataFrame, protocols: List[str], scenario: str):
    return df[(df["protocol"].isin(protocols)) & (df["scenario"] == scenario)].copy()


def latency_boxplot(
    df_raw_subscribers: pd.DataFrame, protocols: List[str], scenarios: List[str]
):
    for scenario in scenarios:
        df_filtered = df_raw_subscribers[
            (df_raw_subscribers["protocol"].isin(protocols))
            & (df_raw_subscribers["scenario"] == scenario)
        ].copy()
        df_filtered["latency_ms"] = df_filtered["latency_ns"] / 1_000_000

        fig, ax = plt.subplots()
        sns.boxplot(
            x="protocol",
            y="latency_ms",
            data=df_filtered,
            palette=palette,
            whis=(0, 99),  # type: ignore
            showfliers=False,
            ax=ax,
        )
        ax.set_xlabel("")
        ax.set_ylabel("Latenz in ms")

        fig.savefig(f"{scenario}_latency_boxplot.pdf")


def resources_barplot(
    df_resources: pd.DataFrame, protocols: List[str], scenarios: List[str]
):
    for scenario in scenarios:
        df_filtered = filter_dataframe(df_resources, protocols, scenario)

        fig, ax = plt.subplots()
        sns.barplot(x="role", y="cpu_median", data=df_filtered, hue="protocol")
        ax.set_ylabel("CPU-Auslastung (Median) in %")

        fig.savefig(f"{scenario}_cpu_barplot.pdf")


comparison_data = {
    "latency": pd.read_parquet("analysis/dataframes/latency.parquet"),
    "packet_loss": pd.read_parquet("analysis/dataframes/packet_loss.parquet"),
    "throughput": pd.read_parquet("analysis/dataframes/throughput.parquet"),
    "resources": pd.read_parquet("analysis/dataframes/resources.parquet"),
    "raw_subscribers": pd.read_parquet("analysis/dataframes/raw_subscribers.parquet"),
    "raw_resources": pd.read_parquet("analysis/dataframes/raw_resources.parquet"),
}

protocols = ["mqtt", "nats"]
scenarios = ["00_baseline", "01_pl_mid", "02_pl_high"]

# latency_boxplot(comparison_data["raw_subscribers"], protocols, scenarios)
resources_barplot(comparison_data["resources"], protocols, scenarios)
