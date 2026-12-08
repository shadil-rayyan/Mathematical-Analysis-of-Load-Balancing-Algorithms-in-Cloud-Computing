"""CSV artifacts, console summary, and figures."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from loadbalancing.config import ALGORITHMS, ExperimentConfig


def write_csv(dataframe: pd.DataFrame, path: Path) -> None:
    """Write a dataframe to CSV with a deterministic column order."""
    path.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_csv(path, index=False)


def print_summary(summary: pd.DataFrame) -> None:
    """Print a compact table suitable for checking report values."""
    columns = [
        "experiment",
        "algorithm",
        "max_load_mean",
        "load_std_dev_mean",
        "overloaded_servers_mean",
        "overload_percentage_mean",
    ]
    display = summary[columns].copy()
    for column in columns[2:]:
        display[column] = display[column].map(lambda value: f"{value:.3f}")
    print("\nSUMMARY (means across independent trials)\n")
    print(display.to_string(index=False))


def _plot_maximum_load(summary: pd.DataFrame, output_path: Path) -> None:
    experiments = list(summary["experiment"].drop_duplicates())
    x = np.arange(len(experiments), dtype=float)
    width = 0.36

    fig, ax = plt.subplots(figsize=(10, 6))
    for offset, algorithm in zip((-width / 2, width / 2), ALGORITHMS):
        subset = (
            summary[summary["algorithm"] == algorithm]
            .set_index("experiment")
            .reindex(experiments)
        )
        ax.bar(
            x + offset,
            subset["max_load_mean"],
            width,
            yerr=subset["max_load_std"].fillna(0),
            capsize=4,
            label=algorithm,
        )

    ax.set_title("Mean Maximum Server Load Across Trials")
    ax.set_xlabel("Workload configuration")
    ax.set_ylabel("Maximum jobs on a server")
    ax.set_xticks(x, experiments)
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path, dpi=200)
    plt.close(fig)


def _plot_load_distribution(
    configs: Iterable[ExperimentConfig],
    load_samples: dict[tuple[str, str], list[int]],
    output_path: Path,
) -> None:
    config_list = tuple(configs)
    if not config_list:
        raise ValueError("at least one experiment configuration is required for plotting")
    columns = min(2, len(config_list))
    rows = int(np.ceil(len(config_list) / columns))
    fig, axes = plt.subplots(rows, columns, figsize=(6 * columns, 4 * rows), squeeze=False)
    axes_flat = axes.flat

    for ax, config in zip(axes_flat, config_list):
        random_loads = load_samples[(config.experiment, ALGORITHMS[0])]
        two_choice_loads = load_samples[(config.experiment, ALGORITHMS[1])]
        largest = max(max(random_loads), max(two_choice_loads))
        bins = np.arange(-0.5, largest + 1.5, 1)

        ax.hist(random_loads, bins=bins, alpha=0.55, label=ALGORITHMS[0])
        ax.hist(two_choice_loads, bins=bins, alpha=0.55, label=ALGORITHMS[1])
        ax.set_title(f"{config.experiment}: n={config.servers}, m={config.jobs}")
        ax.set_xlabel("Jobs assigned to a server")
        ax.set_ylabel("Server observations across trials")
        ax.grid(axis="y", alpha=0.2)
        ax.legend(fontsize="small")

    for ax in list(axes.flat)[len(config_list) :]:
        ax.set_visible(False)

    fig.suptitle("Server Load Distributions Across Independent Trials", y=1.01)
    fig.tight_layout()
    fig.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def _plot_overload(summary: pd.DataFrame, output_path: Path) -> None:
    experiments = list(summary["experiment"].drop_duplicates())
    x = np.arange(len(experiments), dtype=float)
    width = 0.36

    fig, ax = plt.subplots(figsize=(10, 6))
    for offset, algorithm in zip((-width / 2, width / 2), ALGORITHMS):
        subset = (
            summary[summary["algorithm"] == algorithm]
            .set_index("experiment")
            .reindex(experiments)
        )
        ax.bar(
            x + offset,
            subset["overload_percentage_mean"],
            width,
            yerr=subset["overload_percentage_std"].fillna(0),
            capsize=4,
            label=algorithm,
        )

    ax.set_title("Mean Overloaded-Server Percentage Across Trials")
    ax.set_xlabel("Workload configuration")
    ax.set_ylabel("Overloaded servers (%)")
    ax.set_xticks(x, experiments)
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path, dpi=200)
    plt.close(fig)


def _plot_analytical_vs_simulation(analytical: pd.DataFrame, output_path: Path) -> None:
    experiments = list(analytical["experiment"].drop_duplicates())
    x = np.arange(len(experiments), dtype=float)
    width = 0.36
    indexed = analytical.set_index("experiment").reindex(experiments)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar(
        x - width / 2,
        indexed["theoretical_expected_overload_percentage"],
        width,
        label="Theoretical (Random Assignment)",
    )
    ax.bar(
        x + width / 2,
        indexed["simulated_random_overload_percentage_mean"],
        width,
        yerr=indexed["simulated_random_overload_percentage_std"].fillna(0),
        capsize=4,
        label="Simulated Random Assignment",
    )
    ax.set_title("Random Assignment: Theoretical vs Simulated Overload Percentage")
    ax.set_xlabel("Workload configuration")
    ax.set_ylabel("Overloaded servers (%)")
    ax.set_xticks(x, experiments)
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path, dpi=200)
    plt.close(fig)


def generate_plots(
    summary: pd.DataFrame,
    configs: Iterable[ExperimentConfig],
    load_samples: dict[tuple[str, str], list[int]],
    output_dir: Path,
    analytical: pd.DataFrame | None = None,
) -> None:
    """Generate the four report figures."""
    output_dir.mkdir(parents=True, exist_ok=True)
    _plot_maximum_load(summary, output_dir / "maximum_load.png")
    _plot_load_distribution(configs, load_samples, output_dir / "load_distribution.png")
    _plot_overload(summary, output_dir / "overload_comparison.png")
    if analytical is not None:
        _plot_analytical_vs_simulation(analytical, output_dir / "analytical_vs_simulation.png")
