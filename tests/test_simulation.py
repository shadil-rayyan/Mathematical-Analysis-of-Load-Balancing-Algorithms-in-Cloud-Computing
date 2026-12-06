import math
import random
import tempfile
import unittest
from pathlib import Path

from simulation import (
    ALGORITHMS,
    DEFAULT_CONFIGS,
    binomial_sf_geq,
    build_comparison_table,
    collect_metrics,
    power_of_two_choices,
    random_assignment,
    run_simulations,
    theoretical_baselines,
    write_latex_tables,
)


class AllocationTests(unittest.TestCase):
    def test_random_assignment_preserves_job_count(self):
        loads = random_assignment(servers=8, jobs=137, rng=random.Random(10))
        self.assertEqual(len(loads), 8)
        self.assertEqual(sum(loads), 137)
        self.assertTrue(all(isinstance(load, int) and load >= 0 for load in loads))

    def test_two_choices_preserves_job_count(self):
        loads = power_of_two_choices(servers=8, jobs=137, rng=random.Random(10))
        self.assertEqual(len(loads), 8)
        self.assertEqual(sum(loads), 137)
        self.assertTrue(all(isinstance(load, int) and load >= 0 for load in loads))

    def test_single_server_configuration(self):
        self.assertEqual(random_assignment(1, 25, random.Random(1)), [25])
        self.assertEqual(power_of_two_choices(1, 25, random.Random(1)), [25])

    def test_zero_jobs(self):
        self.assertEqual(random_assignment(4, 0, random.Random(2)), [0, 0, 0, 0])
        self.assertEqual(power_of_two_choices(4, 0, random.Random(2)), [0, 0, 0, 0])

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            random_assignment(0, 10, random.Random(1))
        with self.assertRaises(ValueError):
            power_of_two_choices(4, -1, random.Random(1))

    def test_metrics(self):
        metrics = collect_metrics([1, 2, 3, 4], threshold=3)
        self.assertEqual(metrics["max_load"], 4)
        self.assertEqual(metrics["mean_load"], 2.5)
        self.assertEqual(metrics["overloaded_servers"], 2)
        self.assertEqual(metrics["overload_percentage"], 50.0)
        self.assertAlmostEqual(metrics["within_trial_variance"], 1.25)
        self.assertAlmostEqual(metrics["load_std_dev"], math.sqrt(1.25))

    def test_overload_formula_bounds(self):
        metrics = collect_metrics([12, 11, 0], threshold=12)
        self.assertEqual(metrics["overloaded_servers"], 1)
        self.assertAlmostEqual(metrics["overload_percentage"], 100 / 3)

    def test_comparison_table_calculates_improvement(self):
        _, summary, _ = run_simulations(trials=2, base_seed=7)
        comparison = build_comparison_table(summary)
        self.assertEqual(len(comparison), 4)
        self.assertIn("max_load_improvement_pct", comparison.columns)
        self.assertTrue((comparison["max_load_improvement_pct"] >= 0).all())

    def test_theoretical_baselines_are_valid_and_match_known_values(self):
        baselines = theoretical_baselines([DEFAULT_CONFIGS[0], DEFAULT_CONFIGS[3]])
        row0 = baselines.iloc[0]
        row3 = baselines.iloc[1]
        self.assertAlmostEqual(row0["theoretical_variance"], 9.8)
        self.assertAlmostEqual(row0["theoretical_std_dev"], math.sqrt(9.8))
        self.assertAlmostEqual(row0["individual_overload_probability"], 0.3020652753188485, places=9)
        self.assertAlmostEqual(row0["theoretical_expected_overload_percentage"], 30.206527531884852, places=7)
        self.assertAlmostEqual(row3["individual_overload_probability"], 0.02759725630175296, places=9)
        self.assertAlmostEqual(row3["theoretical_expected_overload_percentage"], 2.759725630175296, places=7)
        self.assertTrue((baselines["chernoff_single_server_upper_bound"] >= 0).all())
        self.assertTrue((baselines["chernoff_max_load_union_upper_bound"] <= 1.0).all())
        # union bound is mathematically valid but non-informative for these configs
        self.assertEqual(row0["chernoff_max_load_union_upper_bound"], 1.0)
        self.assertFalse(bool(row0["chernoff_union_bound_informative"]))

    def test_binomial_sf_known_value(self):
        self.assertAlmostEqual(binomial_sf_geq(12, 500, 1 / 50), 0.3020652753188485, places=9)

    def test_latex_tables_are_generated(self):
        _, summary, _ = run_simulations(trials=2, base_seed=9)
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "latex_tables.tex"
            write_latex_tables(summary, output_path)
            self.assertTrue(output_path.is_file())
            contents = output_path.read_text(encoding="utf-8")
            self.assertEqual(contents.count(r"\begin{table}"), 3)
            self.assertIn("Improvement", contents)

    def test_experiment_is_reproducible(self):
        first_trials, first_summary, _ = run_simulations(trials=3, base_seed=42)
        second_trials, second_summary, _ = run_simulations(trials=3, base_seed=42)
        self.assertTrue(first_trials.equals(second_trials))
        self.assertTrue(first_summary.equals(second_summary))

    def test_full_run_covers_all_configs_and_invariants(self):
        trial_df, summary, _ = run_simulations(configs=DEFAULT_CONFIGS, trials=2, base_seed=5)
        # 4 configs * 2 algorithms * 2 trials
        self.assertEqual(len(trial_df), 16)
        self.assertEqual(set(trial_df["algorithm"]), set(ALGORITHMS))
        self.assertEqual(set(trial_df["experiment"]), {c.experiment for c in DEFAULT_CONFIGS})
        self.assertEqual(len(summary), 8)
        for _, row in trial_df.iterrows():
            n = int(row["servers"])
            m = int(row["jobs"])
            self.assertEqual(row["mean_load"], m / n)
            self.assertGreaterEqual(row["overloaded_servers"], 0)
            self.assertLessEqual(row["overloaded_servers"], n)
            self.assertAlmostEqual(row["overload_percentage"], 100 * row["overloaded_servers"] / n)
            self.assertGreaterEqual(row["max_load"], 0)
            self.assertGreaterEqual(row["within_trial_variance"], 0)
            self.assertAlmostEqual(row["load_std_dev"], math.sqrt(row["within_trial_variance"]))
        self.assertIn("within_trial_variance_mean", summary.columns)
        self.assertIn("within_trial_variance_std", summary.columns)
        # each algorithm/config has exactly trial count rows
        counts = trial_df.groupby(["experiment", "algorithm"]).size()
        self.assertTrue((counts == 2).all())


if __name__ == "__main__":
    unittest.main()
