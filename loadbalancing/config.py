"""Fixed experiment configuration for the simulation."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ExperimentConfig:
    """One fixed server/job workload configuration."""

    experiment: str
    servers: int
    jobs: int

    @property
    def average_load(self) -> float:
        return self.jobs / self.servers

    @property
    def overload_threshold(self) -> int:
        # A server is overloaded when its load is >= this threshold.
        return math.ceil(1.2 * self.average_load)


DEFAULT_CONFIGS: tuple[ExperimentConfig, ...] = (
    ExperimentConfig("Experiment 1", servers=5000, jobs=1),
    ExperimentConfig("Experiment 2", servers=100, jobs=1_000),
    ExperimentConfig("Experiment 3", servers=500, jobs=5_000),
    ExperimentConfig("Experiment 4", servers=100, jobs=10_000),
)

ALGORITHMS = ("Random Assignment", "Power of Two Choices")

TRIALS = 30
BASE_SEED = 42
OUTPUT_DIR = Path("results")
