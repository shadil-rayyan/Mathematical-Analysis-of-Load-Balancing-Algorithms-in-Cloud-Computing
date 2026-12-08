"""Analytical baselines and result comparison for the simulation."""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np
import pandas as pd

from loadbalancing.config import ALGORITHMS, ExperimentConfig


def binomial_sf_geq(threshold: int, jobs: int, probability: float) -> float:
    """Return P(X >= threshold) for X~Binomial(jobs, probability), stably."""
    if threshold <= 0:
        return 1.0
    if threshold > jobs:
        return 0.0
    q = 1.0 - probability
    logs = []
    for k in range(threshold, jobs + 1):
        logs.append(
            math.lgamma(jobs + 1)
            - math.lgamma(k + 1)
            - math.lgamma(jobs - k + 1)
            + k * math.log(probability)
            + (jobs - k) * math.log(q)
        )
    m = max(logs)
    return float(math.exp(m + math.log(sum(math.exp(x - m) for x in logs))))


def theoretical_baselines(
    configs: Iterable[ExperimentConfig],
    summary: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Calculate one-choice binomial/Chernoff baselines for Random Assignment.

    For a fixed server under random assignment, L_i ~ Binomial(m, 1/n).
    The exact overload probability is P(L_i >= T). The Chernoff/union bounds
    apply to this one-choice model only, not to Power of Two Choices.
    """
    rows: list[dict[str, float | int | str]] = []
    for config in configs:
        mean = config.average_load
        variance = mean * (1.0 - 1.0 / config.servers)
        threshold = config.overload_threshold
        delta = threshold / mean - 1.0
        individual_overload_probability = binomial_sf_geq(
            threshold, config.jobs, 1.0 / config.servers
        )

        # P(L_i >= (1 + delta) * mean) <= (e^delta / (1 + delta)^(1 + delta))^mean.
        log_single_bound = mean * (delta - (1.0 + delta) * math.log1p(delta))
        chernoff_single_bound = math.exp(log_single_bound) if log_single_bound > -745 else 0.0
        union_bound = min(1.0, config.servers * chernoff_single_bound)

        theoretical_pct = 100.0 * individual_overload_probability
        row: dict[str, float | int | str | bool] = {
            "experiment": config.experiment,
            "servers": config.servers,
            "jobs": config.jobs,
            "average_load": mean,
            "theoretical_variance": variance,
            "theoretical_std_dev": math.sqrt(variance),
            "overload_threshold": threshold,
            "individual_overload_probability": individual_overload_probability,
            "theoretical_expected_overload_percentage": theoretical_pct,
            "chernoff_delta": delta,
            "chernoff_single_server_upper_bound": chernoff_single_bound,
            "chernoff_max_load_union_upper_bound": union_bound,
            "chernoff_union_bound_informative": union_bound < 1.0,
        }
        if summary is not None:
            match = summary[
                (summary["experiment"] == config.experiment)
                & (summary["algorithm"] == ALGORITHMS[0])
            ]
            if not match.empty:
                simulated = float(match.iloc[0]["overload_percentage_mean"])
                simulated_std = float(match.iloc[0]["overload_percentage_std"])
                row["simulated_random_overload_percentage_mean"] = simulated
                row["simulated_random_overload_percentage_std"] = simulated_std
                row["simulated_minus_theoretical_overload_percentage"] = simulated - theoretical_pct
        rows.append(row)
    return pd.DataFrame(rows)


def build_comparison_table(summary: pd.DataFrame) -> pd.DataFrame:
    """Create one wide row per configuration with both algorithms side by side."""
    keys = [
        "experiment",
        "servers",
        "jobs",
        "average_load",
        "overload_threshold",
    ]
    metric_columns = [
        "max_load_mean",
        "max_load_std",
        "within_trial_variance_mean",
        "within_trial_variance_std",
        "load_std_dev_mean",
        "load_std_dev_std",
        "overloaded_servers_mean",
        "overloaded_servers_std",
        "overload_percentage_mean",
        "overload_percentage_std",
    ]

    random_rows = summary.loc[summary["algorithm"] == ALGORITHMS[0], keys + metric_columns].copy()
    two_choice_rows = summary.loc[summary["algorithm"] == ALGORITHMS[1], keys + metric_columns].copy()
    random_rows.columns = keys + [f"random_{column}" for column in metric_columns]
    two_choice_rows.columns = keys + [f"two_choices_{column}" for column in metric_columns]
    comparison = pd.merge(random_rows, two_choice_rows, on=keys, validate="one_to_one")

    random_max = pd.to_numeric(comparison["random_max_load_mean"], errors="coerce").astype(float)
    two_max = pd.to_numeric(comparison["two_choices_max_load_mean"], errors="coerce").astype(float)
    comparison["max_load_improvement_pct"] = np.where(
        random_max.to_numpy() > 0,
        (random_max.to_numpy() - two_max.to_numpy()) / random_max.to_numpy() * 100.0,
        0.0,
    )
    return pd.DataFrame(comparison)
