"""Run the fixed simulation and write all artifacts to results/."""

from __future__ import annotations

from loadbalancing.analysis import build_comparison_table, theoretical_baselines
from loadbalancing.config import BASE_SEED, DEFAULT_CONFIGS, OUTPUT_DIR, TRIALS
from loadbalancing.reporting import generate_plots, print_summary, write_csv
from loadbalancing.simulation import run_simulations


def run_pipeline() -> None:
    """Execute the fixed experiment and persist every output."""
    trial_df, summary, load_samples = run_simulations(
        configs=DEFAULT_CONFIGS,
        trials=TRIALS,
        base_seed=BASE_SEED,
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    comparison = build_comparison_table(summary)
    analytical = theoretical_baselines(DEFAULT_CONFIGS, summary=summary)

    write_csv(trial_df, OUTPUT_DIR / "raw_results.csv")
    write_csv(summary, OUTPUT_DIR / "summary_results.csv")
    write_csv(comparison, OUTPUT_DIR / "comparison_results.csv")
    write_csv(analytical, OUTPUT_DIR / "analytical_results.csv")
    generate_plots(summary, DEFAULT_CONFIGS, load_samples, OUTPUT_DIR, analytical=analytical)

    print_summary(summary)
    print(f"\nSaved CSVs and plots in: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    run_pipeline()
