import pandas as pd
import seaborn as sns
from matplotlib import pyplot as plt

# Styling
sns.set_style("whitegrid")
sns.set_context("paper", font_scale=1.2)
colors = sns.color_palette("colorblind")
sns.set_palette(colors)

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


def save_plot(filename):
    """Speichert Plot"""
    if "." not in filename:
        filename += ".pdf"

    plt.savefig(filename)


def violin(df_subscribers: pd.DataFrame, protocol: str, scenario: str):
    df_filtered = df_subscribers[
        (df_subscribers["protocol"] == "mqtt")
        & (df_subscribers["scenario"] == "00_baseline")
    ].copy()

    df_filtered["latency_ms"] = df_filtered["latency_ns"] / 1_000_000

    fig, ax = plt.subplots()

    sns.violinplot(data=df_filtered, y="latency_ms", inner="box", cut=0, ax=ax)

    ax.set_ylabel("Latenz (ms)")
    ax.set_xlabel("")
    ax.set_title("Latenzverteilung - MQTT Baseline")

    ax.set_ylim(bottom=0)

    plt.savefig("mqtt_baseline_latency_violin.pdf", bbox_inches="tight", dpi=300)
    plt.show()


comparison_data = {
    "latency": pd.read_parquet("analysis/dataframes/latency.parquet"),
    "packet_loss": pd.read_parquet("analysis/dataframes/packet_loss.parquet"),
    "throughput": pd.read_parquet("analysis/dataframes/throughput.parquet"),
    "resources": pd.read_parquet("analysis/dataframes/resources.parquet"),
    "raw_subscribers": pd.read_parquet("analysis/dataframes/raw_subscribers.parquet"),
    "raw_resources": pd.read_parquet("analysis/dataframes/raw_resources.parquet"),
}

print(comparison_data)
