"""Core model: allocation algorithms, metrics, and trial execution."""

from __future__ import annotations

import random
from typing import Callable, Iterable

import numpy as np
import pandas as pd

from loadbalancing.config import ALGORITHMS, DEFAULT_CONFIGS, ExperimentConfig


def validate_problem_size(servers: int, jobs: int) -> None:
    """Reject invalid server/job counts with a helpful error."""
    if not isinstance(servers, int) or isinstance(servers, bool) or servers < 1:
        raise ValueError("servers must be a positive integer")
    if not isinstance(jobs, int) or isinstance(jobs, bool) or jobs < 0:
        raise ValueError("jobs must be a non-negative integer")


def random_assignment(servers: int, jobs: int, rng: random.Random) -> list[int]:
    """Assign each job to one uniformly selected server."""
    validate_problem_size(servers, jobs)
    loads = [0] * servers

    for _ in range(jobs):
        selected = rng.randrange(servers)
        loads[selected] += 1

    return loads


def power_of_two_choices(servers: int, jobs: int, rng: random.Random) -> list[int]:
    """Assign each job to the less-loaded of two random server choices.

    The two choices are sampled independently with replacement, matching the
    wording of the mathematical model. Consequently, both samples may refer
    to the same server. If the sampled servers have equal loads, the tie is
    broken uniformly between the two sampled positions.
    """
    validate_problem_size(servers, jobs)
    loads = [0] * servers

    for _ in range(jobs):
        first = rng.randrange(servers)
        second = rng.randrange(servers)

        if loads[first] < loads[second]:
            selected = first
        elif loads[second] < loads[first]:
            selected = second
        else:
            selected = (first, second)[rng.randrange(2)]

        loads[selected] += 1

    return loads


def collect_metrics(loads: Iterable[int], threshold: int) -> dict[str, float | int]:
    """Calculate the metrics for one completed trial."""
    load_array = np.asarray(list(loads), dtype=np.int64)
    if load_array.ndim != 1 or load_array.size == 0:
        raise ValueError("loads must contain at least one server load")
    if np.any(load_array < 0):
        raise ValueError("server loads cannot be negative")

    overloaded = int(np.count_nonzero(load_array >= threshold))
    server_count = int(load_array.size)

    return {
        "max_load": int(load_array.max()),
        # Mean server load within this trial (should equal m/n when total is conserved).
        "mean_load": float(load_array.mean()),
        # Population variance/SD across servers within this individual trial.
        "within_trial_variance": float(load_array.var(ddof=0)),
        "load_std_dev": float(load_array.std(ddof=0)),
        "overloaded_servers": overloaded,
        "overload_percentage": 100.0 * overloaded / server_count,
    }


def _trial_seed(base_seed: int, config_index: int, trial_index: int, algorithm_index: int) -> int:
    """Create deterministic, separate RNG seeds without using Python hash()."""
    return base_seed + config_index * 1_000_000 + trial_index * 10 + algorithm_index


def run_simulations(
    configs: Iterable[ExperimentConfig] = DEFAULT_CONFIGS,
    trials: int = 30,
    base_seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[tuple[str, str], list[int]]]:
    """Run all configurations and return trial rows, summary rows, load samples.

    The summary's *_mean fields average the metric over independent trials.
    The corresponding *_sd fields are sample standard deviations (ddof=1)
    across trials. `load_std_dev` itself is first calculated across servers
    inside each trial, then summarized across trials.
    """
    if not isinstance(trials, int) or isinstance(trials, bool) or trials < 1:
        raise ValueError("trials must be a positive integer")
    if not isinstance(base_seed, int) or isinstance(base_seed, bool):
        raise ValueError("base_seed must be an integer")

    config_list = tuple(configs)
    if not config_list:
        raise ValueError("at least one experiment configuration is required")
    for config in config_list:
        validate_problem_size(config.servers, config.jobs)

    algorithms: tuple[Callable[[int, int, random.Random], list[int]], ...] = (
        random_assignment,
        power_of_two_choices,
    )
    trial_rows: list[dict[str, object]] = []
    load_samples: dict[tuple[str, str], list[int]] = {
        (config.experiment, algorithm_name): []
        for config in config_list
        for algorithm_name in ALGORITHMS
    }

    for config_index, config in enumerate(config_list):
        threshold = config.overload_threshold

        for trial_index in range(trials):
            for algorithm_index, (algorithm_name, algorithm) in enumerate(
                zip(ALGORITHMS, algorithms)
            ):
                seed = _trial_seed(base_seed, config_index, trial_index, algorithm_index)
                rng = random.Random(seed)
                loads = algorithm(config.servers, config.jobs, rng)
                metrics = collect_metrics(loads, threshold)

                # A guard against accidental changes that violate the model.
                if sum(loads) != config.jobs:
                    raise RuntimeError(
                        f"{algorithm_name} assigned {sum(loads)} jobs; "
                        f"expected {config.jobs}"
                    )

                load_samples[(config.experiment, algorithm_name)].extend(loads)
                trial_rows.append(
                    {
                        "experiment": config.experiment,
                        "servers": config.servers,
                        "jobs": config.jobs,
                        "average_load": config.average_load,
                        "overload_threshold": threshold,
                        "trial": trial_index + 1,
                        "seed": seed,
                        "algorithm": algorithm_name,
                        **metrics,
                    }
                )

    trial_df = pd.DataFrame(trial_rows)
    group_columns = [
        "experiment",
        "servers",
        "jobs",
        "average_load",
        "overload_threshold",
        "algorithm",
    ]
    metric_columns = [
        "max_load",
        "within_trial_variance",
        "load_std_dev",
        "overloaded_servers",
        "overload_percentage",
    ]
    grouped = (
        trial_df.groupby(group_columns, sort=False)[metric_columns]
        .agg(["mean", "std"])
        .reset_index()
    )
    grouped.columns = [
        "_".join(str(part) for part in column if part).rstrip("_")
        if isinstance(column, tuple)
        else str(column)
        for column in grouped.columns
    ]
    grouped["trials"] = trials
    summary = pd.DataFrame(grouped)[
        group_columns
        + [
            "trials",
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
    ]
    return trial_df, summary, load_samples
