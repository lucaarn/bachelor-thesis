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


def filter_dataframe(df: pd.DataFrame, scenario: List[str]):
    df_filtered = df[df["scenario"].isin(scenario)].copy()
    df_filtered["protocol"] = df_filtered["protocol"].str.upper()
    return df_filtered


def latency_boxplot(df_raw_subscribers: pd.DataFrame, scenarios: List[str]):
    for scenario in scenarios:
        df_filtered = filter_dataframe(df_raw_subscribers, [scenario])
        df_filtered["latency_ms"] = df_filtered["latency_ns"] / 1_000_000

        fig, ax = plt.subplots()
        sns.boxplot(
            x="protocol",
            y="latency_ms",
            data=df_filtered,
            hue="protocol",
            whis=(0, 99),  # type: ignore
            showfliers=False,
            ax=ax,
        )
        ax.set_xlabel("")
        ax.set_ylabel("Latenz in ms")

        fig.savefig(f"{scenario}_latency_boxplot.pdf")


def latency_scenarios_lineplot(df_latency: pd.DataFrame, scenarios: List[str]):
    df_filtered = filter_dataframe(df_latency, scenarios)

    fig, ax = plt.subplots()
    sns.lineplot(
        x="scenario", y="latency_median", data=df_filtered, hue="protocol", ax=ax
    )
    ax.set_xlabel("Szenario")
    ax.set_ylabel("Latenz (Median) in ms")
    ax.legend(title="Protokoll")

    fig.savefig(f"{scenarios}_latency_lineplot.pdf")


def throughput_barplot(df_throughput: pd.DataFrame, scenarios: List[str]):
    for scenario in scenarios:
        df_filtered = filter_dataframe(df_throughput, [scenario])
        freq = 200
        if scenario == "03_freq_mid":
            freq = 2000
        elif scenario == "04_freq_high":
            freq = 5000

        fig, ax = plt.subplots()
        sns.barplot(
            x="protocol",
            y="throughput_msg_per_s",
            data=df_filtered,
            hue="protocol",
            ax=ax,
        )
        ax.set_xlabel("")
        ax.set_ylabel("Durchsatz in Nachrichten/s")
        ax.axhline(y=freq, color="red", linestyle="--", label="Frequenz")

        fig.savefig(f"{scenario}_throughput_barplot.pdf")


def resources_cpu_barplot(df_resources: pd.DataFrame, scenarios: List[str]):
    for scenario in scenarios:
        df_filtered = filter_dataframe(df_resources, [scenario])
        df_filtered["role"] = df_filtered["role"].str.capitalize()

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        sns.barplot(x="role", y="cpu_median", data=df_filtered, hue="protocol", ax=ax1)
        ax1.set_xlabel("")
        ax1.set_ylabel("CPU-Auslastung (Median) in %")
        ax1.legend(title="Protokoll")

        sns.barplot(
            x="role", y="memory_median", data=df_filtered, hue="protocol", ax=ax2
        )
        ax2.set_xlabel("")
        ax2.set_ylabel("RAM-Auslastung (Median) in %")
        ax2.legend(title="Protokoll")

        fig.savefig(f"{scenario}_cpu_barplot.pdf")


def resources_ram_barplot(df_resources: pd.DataFrame, scenarios: List[str]):
    for scenario in scenarios:
        df_filtered = filter_dataframe(df_resources, [scenario])
        df_filtered["role"] = df_filtered["role"].str.capitalize()

        fig, ax = plt.subplots()
        sns.barplot(
            x="role", y="memory_median", data=df_filtered, hue="protocol", ax=ax
        )
        ax.set_xlabel("")
        ax.set_ylabel("RAM-Auslastung (Median) in %")
        ax.legend(title="Protokoll")

        fig.savefig(f"{scenario}_ram_barplot.pdf")


comparison_data = {
    "latency": pd.read_parquet("analysis/dataframes/latency.parquet"),
    # "packet_loss": pd.read_parquet("analysis/dataframes/packet_loss.parquet"),
    # "throughput": pd.read_parquet("analysis/dataframes/throughput.parquet"),
    # "resources": pd.read_parquet("analysis/dataframes/resources.parquet"),
    # "raw_subscribers": pd.read_parquet("analysis/dataframes/raw_subscribers.parquet"),
    # "raw_resources": pd.read_parquet("analysis/dataframes/raw_resources.parquet"),
}

# print(comparison_data["latency"])

scenarios = ["00_baseline", "01_pl_mid", "02_pl_high"]

latency_scenarios_lineplot(comparison_data["latency"], scenarios)

# latency_boxplot(comparison_data["raw_subscribers"], scenarios)
# throughput_barplot(comparison_data["throughput"], scenarios)
# resources_cpu_barplot(comparison_data["resources"], scenarios)
# resources_ram_barplot(comparison_data["resources"], scenarios)
