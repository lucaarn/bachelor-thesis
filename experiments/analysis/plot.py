from pathlib import Path
from typing import List

import pandas as pd
import seaborn as sns
from matplotlib import pyplot as plt

# Styling
sns.set_theme("paper", "whitegrid", "colorblind", font_scale=2)

FIG_W = 7.5
FIG_H = FIG_W * (2 / 3)
plt.rcParams.update(
    {
        # Figure
        "figure.figsize": (FIG_W, FIG_H),
        "figure.dpi": 100,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,
        "savefig.format": "pdf",
        # Layout
        "figure.constrained_layout.use": True,
        # Typographie
        "axes.titlesize": "medium",
        "axes.labelsize": "medium",
        "xtick.labelsize": "small",
        "ytick.labelsize": "small",
        "legend.fontsize": "small",
        # Legende & Grid
        "legend.frameon": True,
        "legend.framealpha": 0.9,
        "legend.borderaxespad": 0.8,
        # Achsen & Ränder
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.autolimit_mode": "round_numbers",
        "axes.xmargin": 0.02,
        "axes.ymargin": 0.05,
        # Linien/Marker
        "lines.linewidth": 1.8,
        "lines.markersize": 5,
        "errorbar.capsize": 3,
        # Zahlendarstellung
        "axes.formatter.use_mathtext": True,
        "axes.formatter.limits": (-3, 4),
        "axes.formatter.use_locale": False,
        # PDF/Text-Ausgabe
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)

output_dir = "analysis/plots"


def load_metrics(metric_name: str, scenarios: List[str]) -> pd.DataFrame:
    """Lädt Metriken nur für gegebene Szenarien"""
    dataframes = []
    for scenario in scenarios:
        file_path = Path(
            f"analysis/dataframes/metrics/{metric_name}_{scenario}.parquet"
        )
        if file_path.exists():
            dataframes.append(pd.read_parquet(file_path))

    if dataframes:
        return pd.concat(dataframes, ignore_index=True)
    return pd.DataFrame()


def load_raw_data(data_type: str, scenario: str) -> pd.DataFrame:
    """Lädt Rohdaten für ein Szenario"""
    file_path = Path(f"analysis/dataframes/raw/{data_type}_{scenario}.parquet")
    if file_path.exists():
        return pd.read_parquet(file_path)
    return pd.DataFrame()


def format_dataframe(df: pd.DataFrame):
    """Formatiert Protokoll-Namen zu Großbuchstaben, wandelt Payload-Größe und Frequenz in numerische Werte um"""
    df = df.copy()
    df["protocol"] = df["protocol"].str.upper()
    df["payload_size"] = pd.to_numeric(df["payload_size"])
    df["frequency"] = pd.to_numeric(df["frequency"])
    return df


def generate_x_label(x):
    if x == "payload_size":
        return "Payload-Größe in Byte"
    elif x == "frequency":
        return "Nachrichtenfrequenz in Hz"
    elif x == "scenario":
        return "Szenario"
    else:
        return ""


def latency_boxplot(scenarios: List[str]):
    for scenario in scenarios:
        df = load_raw_data("subscribers", scenario)
        if df.empty:
            continue

        df = format_dataframe(df)
        df["latency_ms"] = df["latency_ns"] / 1_000_000

        fig, ax = plt.subplots()
        sns.boxplot(
            x="protocol",
            y="latency_ms",
            data=df,
            hue="protocol",
            whis=(0, 99),  # type: ignore
            showfliers=False,
            ax=ax,
        )
        ax.set_xlabel("")
        ax.set_ylabel("Latenz in ms")

        output_path = Path(output_dir) / f"{scenario}_latency_boxplot.pdf"
        fig.savefig(output_path)
        plt.close(fig)


def latency_scenarios_lineplot(scenarios: List[str], x, log=True):
    df = load_metrics("latency", scenarios)
    if df.empty:
        return

    df = format_dataframe(df)

    fig, ax = plt.subplots()
    sns.lineplot(
        x=x,
        y="latency_median",
        data=df,
        marker="o",
        hue="protocol",
        ax=ax,
    )
    ax.set_xlabel(generate_x_label(x))
    ax.set_ylabel("Latenz (Median) in ms")
    ax.set_xlim(df[x].min(), df[x].max())
    ax.set_ylim(0)
    if log:
        ax.set_xscale("log")
    ax.legend(title="Protokoll")

    scenarios_str = "_".join(scenarios)
    output_path = Path(output_dir) / f"{scenarios_str}_latency_lineplot.pdf"
    fig.savefig(output_path)
    plt.close(fig)


def latency_scenarios_barplot(scenarios: List[str], x):
    df = load_metrics("latency", scenarios)
    if df.empty:
        return

    df = format_dataframe(df)

    fig, ax = plt.subplots()
    sns.barplot(
        x=x,
        y="latency_median",
        data=df,
        hue="protocol",
        ax=ax,
    )
    ax.set_xlabel(generate_x_label(x))
    ax.set_ylabel("Latenz (Median) in ms")
    ax.set_ylim(0)
    ax.legend(title="Protokoll")

    scenarios_str = "_".join(scenarios)
    output_path = Path(output_dir) / f"{scenarios_str}_latency_barplot.pdf"
    fig.savefig(output_path)
    plt.close(fig)


def jitter_scenarios_lineplot(scenarios: List[str], x, log=True):
    df = load_metrics("latency", scenarios)
    if df.empty:
        return

    df = format_dataframe(df)

    fig, ax = plt.subplots()
    sns.lineplot(x=x, y="latency_std", data=df, marker="o", hue="protocol", ax=ax)
    ax.set_xlabel(generate_x_label(x))
    ax.set_ylabel("Jitter in ms")
    ax.set_xlim(df[x].min(), df[x].max())
    ax.set_ylim(0)
    if log:
        ax.set_xscale("log")
    ax.legend(title="Protokoll")

    scenarios_str = "_".join(scenarios)
    output_path = Path(output_dir) / f"{scenarios_str}_jitter_lineplot.pdf"
    fig.savefig(output_path)
    plt.close(fig)


def jitter_scenarios_barplot(scenarios: List[str], x):
    df = load_metrics("latency", scenarios)
    if df.empty:
        return

    df = format_dataframe(df)

    fig, ax = plt.subplots()
    sns.barplot(
        x=x,
        y="latency_std",
        data=df,
        hue="protocol",
        ax=ax,
    )
    ax.set_xlabel(generate_x_label(x))
    ax.set_ylabel("Jitter in ms")
    ax.set_ylim(0)
    ax.legend(title="Protokoll")

    scenarios_str = "_".join(scenarios)
    output_path = Path(output_dir) / f"{scenarios_str}_jitter_barplot.pdf"
    fig.savefig(output_path)
    plt.close(fig)


def throughput_barplot(scenarios: List[str]):
    df = load_metrics("throughput", scenarios)
    if df.empty:
        return

    df = format_dataframe(df)

    for scenario in scenarios:
        df_filtered = df[df["scenario"] == scenario]
        if df_filtered.empty:
            continue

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
        ax.axhline(
            y=df_filtered["frequency"].mean(),
            color="red",
            linestyle="--",
            label="Frequenz",
        )

        output_path = Path(output_dir) / f"{scenario}_throughput_barplot.pdf"
        fig.savefig(output_path)
        plt.close(fig)


def resources_barplot(scenarios: List[str]):
    df = load_metrics("resources", scenarios)
    if df.empty:
        return

    df = format_dataframe(df)
    df["role"] = df["role"].str.capitalize()

    for scenario in scenarios:
        df_filtered = df[df["scenario"] == scenario]
        if df_filtered.empty:
            continue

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

        output_path = Path(output_dir) / f"{scenario}_resources_barplot.pdf"
        plt.close(fig)
        fig.savefig(output_path)


def resources_cpu_barplot(scenarios: List[str]):
    df = load_metrics("resources", scenarios)
    if df.empty:
        return

    df = format_dataframe(df)
    df["role"] = df["role"].str.capitalize()

    for scenario in scenarios:
        df_filtered = df[df["scenario"] == scenario]
        if df_filtered.empty:
            continue

        fig, ax = plt.subplots()
        sns.barplot(x="role", y="cpu_median", data=df_filtered, hue="protocol", ax=ax)
        ax.set_xlabel("")
        ax.set_ylabel("CPU-Auslastung (Median) in %")
        ax.legend(title="Protokoll")

        output_path = Path(output_dir) / f"{scenario}_resources_cpu_barplot.pdf"
        plt.close(fig)
        fig.savefig(output_path)


def resources_ram_barplot(scenarios: List[str]):
    df = load_metrics("resources", scenarios)
    if df.empty:
        return

    df = format_dataframe(df)
    df["role"] = df["role"].str.capitalize()

    for scenario in scenarios:
        df_filtered = df[df["scenario"] == scenario]
        if df_filtered.empty:
            continue

        fig, ax = plt.subplots()
        sns.barplot(
            x="role", y="memory_median", data=df_filtered, hue="protocol", ax=ax
        )
        ax.set_xlabel("")
        ax.set_ylabel("RAM-Auslastung (Median) in %")
        ax.legend(title="Protokoll")

        output_path = Path(output_dir) / f"{scenario}_resources_ram_barplot.pdf"
        plt.close(fig)
        fig.savefig(output_path)


def resources_cpu_scenarios_lineplot(
    scenarios: List[str], roles: List[str], x, log=True
):
    df = load_metrics("resources", scenarios)
    if df.empty:
        return

    df = format_dataframe(df)

    for role in roles:
        df_filtered = df[df["role"] == role].copy()
        df_filtered["role"] = df_filtered["role"].str.capitalize()

        fig, ax = plt.subplots()
        sns.lineplot(
            x=x,
            y="cpu_median",
            data=df_filtered,
            marker="o",
            hue="protocol",
            ax=ax,
        )
        ax.set_xlabel(generate_x_label(x))
        ax.set_ylabel("CPU-Auslastung (Median) in %")
        ax.set_xlim(df[x].min(), df[x].max())
        if log:
            ax.set_xscale("log")
        ax.legend(title="Protokoll")

        scenarios_str = "_".join(scenarios)
        output_path = (
            Path(output_dir) / f"{scenarios_str}_{role}_resources_cpu_lineplot.pdf"
        )
        fig.savefig(output_path)
        plt.close(fig)


def resources_cpu_scenarios_barplot(scenarios: List[str], roles: List[str], x):
    df = load_metrics("resources", scenarios)
    if df.empty:
        return

    df = format_dataframe(df)

    for role in roles:
        df_filtered = df[df["role"] == role].copy()
        df_filtered["role"] = df_filtered["role"].str.capitalize()

        fig, ax = plt.subplots()
        sns.barplot(
            x=x,
            y="cpu_median",
            data=df_filtered,
            hue="protocol",
            ax=ax,
        )
        ax.set_xlabel(generate_x_label(x))
        ax.set_ylabel("CPU-Auslastung (Median) in %")
        ax.legend(title="Protokoll")

        scenarios_str = "_".join(scenarios)
        output_path = (
            Path(output_dir) / f"{scenarios_str}_{role}_resources_cpu_barplot.pdf"
        )
        fig.savefig(output_path)
        plt.close(fig)


def resources_ram_scenarios_lineplot(
    scenarios: List[str], roles: List[str], x, log=True
):
    df = load_metrics("resources", scenarios)
    if df.empty:
        return

    df = format_dataframe(df)

    for role in roles:
        df_filtered = df[df["role"] == role].copy()
        df_filtered["role"] = df_filtered["role"].str.capitalize()

        fig, ax = plt.subplots()
        sns.lineplot(
            x=x,
            y="memory_median",
            data=df_filtered,
            marker="o",
            hue="protocol",
            ax=ax,
        )
        ax.set_xlabel(generate_x_label(x))
        ax.set_ylabel("RAM-Auslastung (Median) in %")
        ax.set_xlim(df[x].min(), df[x].max())
        if log:
            ax.set_xscale("log")
        ax.legend(title="Protokoll")

        scenarios_str = "_".join(scenarios)
        output_path = (
            Path(output_dir) / f"{scenarios_str}_{role}_resources_ram_lineplot.pdf"
        )
        fig.savefig(output_path)
        plt.close(fig)


def resources_ram_scenarios_barplot(scenarios: List[str], roles: List[str], x):
    df = load_metrics("resources", scenarios)
    if df.empty:
        return

    df = format_dataframe(df)

    for role in roles:
        df_filtered = df[df["role"] == role].copy()
        df_filtered["role"] = df_filtered["role"].str.capitalize()

        fig, ax = plt.subplots()
        sns.barplot(
            x=x,
            y="memory_median",
            data=df_filtered,
            hue="protocol",
            ax=ax,
        )
        ax.set_xlabel(generate_x_label(x))
        ax.set_ylabel("RAM-Auslastung (Median) in %")
        ax.legend(title="Protokoll")

        scenarios_str = "_".join(scenarios)
        output_path = (
            Path(output_dir) / f"{scenarios_str}_{role}_resources_ram_barplot.pdf"
        )
        fig.savefig(output_path)
        plt.close(fig)


if __name__ == "__main__":
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    roles = ["publisher", "subscriber", "broker"]

    payload_comparison = ["00_baseline", "01_pl_mid", "02_pl_high"]
    frequency_comparison = ["00_baseline", "03_freq_mid", "04_freq_high"]
    scale_comparison = ["00_baseline", "05_scale_pub", "06_scale_sub", "07_scale_both"]
    reliability_comparison = ["00_baseline", "08_reliability"]
    security_comparison = ["00_baseline", "09_security"]
    full_comparison = [
        "00_baseline",
        "01_pl_mid",
        "02_pl_high",
        "03_freq_mid",
        "04_freq_high",
        "05_scale_pub",
        "06_scale_sub",
        "07_scale_both",
        "08_reliability",
        "09_security",
        "10_full",
    ]

    x_payload = "payload_size"
    x_frequency = "frequency"
    x_scenario = "scenario"

    # Single Scenario
    # latency_boxplot(["02_pl_high"])
    # throughput_barplot(["00_baseline"])
    # resources_cpu_barplot(["00_baseline"])
    # resources_ram_barplot(["00_baseline"])

    # Multiple Scenarios
    # latency_scenarios_lineplot(frequency_comparison, x_frequency, False)
    latency_scenarios_barplot(security_comparison, x_scenario)
    # jitter_scenarios_lineplot(frequency_comparison, x_frequency, False)
    # jitter_scenarios_barplot(reliability_comparison, x_scenario)
    # resources_cpu_scenarios_lineplot(frequency_comparison, roles, x_frequency)
    # resources_ram_scenarios_lineplot(frequency_comparison, roles, x_frequency, False)
    resources_cpu_scenarios_barplot(security_comparison, roles, x_scenario)
    # resources_ram_scenarios_barplot(reliability_comparison, roles, x_scenario)
