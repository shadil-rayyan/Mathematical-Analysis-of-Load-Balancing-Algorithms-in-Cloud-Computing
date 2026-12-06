# Audit, Improvements, Validation, and Results

## Scope
Inspected: `simulation.py`, `tests/test_simulation.py`, `README.md`, `requirements.txt`, `.gitignore`, `results/*`, `AGENTS.md`. No experimental parameters were changed. No results were fabricated; all reported numbers below come from generated CSVs after execution.

## 1. Audit report

### Already correct (preserved)
- **Configs/defaults** (`simulation.py`): 4 experiments only — (50,500), (100,1000), (500,5000), (100,10000); `T=ceil(1.2*m/n)` gives 12,12,12,120; 30 trials; base seed 42.
- **Random Assignment**: each job selects one server uniformly via `rng.randrange(servers)`; `m` increments; fresh `[0]*n` loads per trial.
- **Power of Two Choices**: two servers sampled independently/uniformly **with replacement** (`first` and `second` drawn separately); compares current loads; tie broken uniformly between the two sampled positions (`rng.randrange(2)` chooses sampled position); increments exactly one server; fresh `[0]*n` per trial.
- **State/invariants**: `random.Random` instances passed in (no global RNG state); deterministic seed derivation (`base_seed + config_index*1_000_000 + trial_index*10 + algorithm_index`, no Python `hash()`); per-trial total-load guard `sum(loads)==jobs`; input validation.
- **Metrics**: max load, mean server load (`m/n`), within-trial population SD across servers (`ddof=0`), overloaded count/percentage with overload defined as `L_i >= T`; summary reports mean and sample SD across independent trials (`ddof=1`).
- **Repro/outputs**: deterministic output ordering; existing CSV/plot/LaTeX outputs generated.

### Issues found
1. **Missing required output names/artifact**: no `raw_results.csv`, `summary_results.csv`, `analytical_results.csv`, and no `analytical_vs_simulation.png` (had compatible names only).
2. **Analytical baseline incomplete**: `theoretical_baselines.csv` lacked exact individual-server overload probability `P(L_i>=T)` (binomial tail), expected overload percentage `100*P(L_i>=T)`, and simulated-vs-theoretical Random Assignment comparison. Chernoff union bound was present but not explicitly flagged as non-informative when >=1.
3. **Overload plot metric mismatch**: `overload_comparison.png` plotted mean overloaded-server *count* (with std) instead of mean *overload percentage*.
4. **Tests insufficient for requested correctness claims**: missing checks for full 4-config x 2-algo coverage, expected 240 trial rows (30 trials), per-trial mean==m/n, overload-count bounds/formula, and known-value analytical checks.
5. **Docs gap**: README did not document the new required filenames/plot and the non-informative union-bound case; also had a minor stray LibreOffice lock file `results/.~lock.results.csv#`.
6. **Minor metric naming ambiguity**: per-trial mean load was stored as `average_load` only; added explicit `mean_load` field (kept `average_load` for compatibility).

### Mathematical/assumption notes (confirmed)
- Random Assignment model: `L_i ~ Binomial(m,1/n)`, `E[L_i]=m/n=lambda`, `Var(L_i)=(m/n)(1-1/n)`.
- Exact individual overload probability (computed by stable log-domain binomial tail, equivalent target to `binom.sf(T-1,m,1/n)`): Exp1 0.3020652753 (30.2065%), Exp2 0.3026499139 (30.2650%), Exp3 0.3031099084 (30.3110%), Exp4 0.0275972563 (2.7597%).
- Chernoff bound (delta=0.2): single-server upper bound 0.828732 (Exp1-3), 0.152806 (Exp4). Union bound `min(1,n*bound)` is 1.0 for all four configs — mathematically valid but non-informative for these parameters; it does not identify which server is overloaded and is loose here.
- Chernoff/binomial baseline is for one-choice Random Assignment only; not applied to Power of Two Choices.
- Asymptotic `m=n` max-load formulas are not exact predictions for these `m=10n` / `m=100n` experiments (kept as limitation).

## 2. Changes made (minimum necessary)
- `simulation.py`: added `binomial_sf_geq()` stable exact tail; extended `theoretical_baselines()` with exact probability, expected overload %, simulated Random Assignment comparison, and `chernoff_union_bound_informative`; added `mean_load` per-trial metric; changed overload plot to mean overload percentage with across-trial SD error bars; added `analytical_vs_simulation.png`; wrote required output aliases (`raw_results.csv`, `summary_results.csv`, `analytical_results.csv`) while keeping existing names; included analytical plot in generation.
- `tests/test_simulation.py`: expanded to 13 tests covering load conservation/edge cases, metric formulas, overload bounds, binomial known values, theoretical baseline fields, full 4x2 coverage, 240-row expectation, per-trial mean==m/n, overload % formula, and reproducibility.
- `README.md`: updated output list/names, analytical-vs-simulation plot, exact command, and Chernoff non-informative/Random-Assignment-only notes; added operational trade-offs note.
- `results/`: regenerated all outputs; removed stray `.~lock.results.csv#`.

## 3. Automated correctness tests (executed)
Command:
```bash
python -m unittest discover -s tests -v
```
Result: **Ran 13 tests in 0.115s — OK** (all passed).

Tests include: random/two-choice load conservation and non-negative integers; single-server/zero-job edge cases; invalid input rejection; metric correctness; overload % formula/bounds; comparison improvement calculation; known analytical binomial/variance values; LaTeX generation; reproducibility (identical trial+summary DataFrames for same seed/config); full-run coverage (4 configs x 2 algos x 2 trials = 16 in test; production run 240 rows) and per-row invariants.

## 4. Experimental execution (executed)
Command:
```bash
python simulation.py --trials 30 --seed 42 --output-dir results
```
Reproducibility check: reran same command and SHA256 hashes for `raw_results.csv`, `summary_results.csv`, `analytical_results.csv`, `comparison_results.csv`, `latex_tables.tex` were identical.

## 5. Results (from generated CSVs)

### Summary (mean ± across-trial sample SD)
| Experiment | n | m | lambda | T | Random max load | Two Choices max load | Max-load improvement % | Random overload % | Two Choices overload % | Random load SD | Two Choices load SD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 50 | 500 | 10 | 12 | 18.10 ± 2.29 | 11.63 ± 0.49 | 35.73 | 29.87 ± 3.89 | 2.13 ± 2.03 | 3.15 ± 0.34 | 0.94 ± 0.12 |
| 2 | 100 | 1000 | 10 | 12 | 18.70 ± 1.64 | 11.90 ± 0.31 | 36.36 | 30.07 ± 3.24 | 2.23 ± 1.52 | 3.11 ± 0.20 | 0.92 ± 0.10 |
| 3 | 500 | 5000 | 10 | 12 | 20.63 ± 1.73 | 12.03 ± 0.18 | 41.68 | 30.55 ± 1.22 | 2.53 ± 0.72 | 3.15 ± 0.09 | 0.95 ± 0.03 |
| 4 | 100 | 10000 | 100 | 120 | 125.17 ± 5.17 | 101.83 ± 0.38 | 18.64 | 2.53 ± 1.43 | 0.00 ± 0.00 | 9.80 ± 0.66 | 0.97 ± 0.09 |

(Values rounded from `summary_results.csv`/`comparison_results.csv`; improvement = (random_mean_max - two_choices_mean_max) / random_mean_max * 100.)

### Analytical vs simulated Random Assignment overload
| Experiment | Theoretical P(L_i>=T) | Theoretical overload % | Simulated overload % (mean) | Simulated - theoretical (pp) | Chernoff single-server bound | Union bound P(any>=T) | Union bound informative? |
|---|---:|---:|---:|---:|---:|---:|---|
| 1 | 0.302065 | 30.2065 | 29.8667 | -0.3399 | 0.828732 | 1.0 | No |
| 2 | 0.302650 | 30.2650 | 30.0667 | -0.1983 | 0.828732 | 1.0 | No |
| 3 | 0.303110 | 30.3110 | 30.5467 | +0.2357 | 0.828732 | 1.0 | No |
| 4 | 0.027597 | 2.7597 | 2.5333 | -0.2264 | 0.152806 | 1.0 | No |

Agreement is close (absolute gap <= 0.34 percentage points). The union bound is non-informative (=1.0) for all four configurations, though mathematically valid.

## 6. Concise interpretation
- **Lower maximum load:** Power of Two Choices is lower in all 4 experiments (11.63 vs 18.10; 11.90 vs 18.70; 12.03 vs 20.63; 101.83 vs 125.17).
- **More balanced:** Two Choices has much smaller within-trial load SD (about 0.92-0.97) than Random Assignment (about 3.11-3.15 for lambda=10; 9.80 for lambda=100), and much smaller across-trial max-load SD.
- **Improvement:** Max-load improvement is 35.73%, 36.36%, 41.68%, 18.64% (Experiments 1-4). Overload percentage drops from ~30% to ~2.1-2.5% for Experiments 1-3, and from 2.53% to 0.00% for Experiment 4.
- **Scaling (same average load, larger n):** Random Assignment mean max load rises (18.10 -> 18.70 -> 20.63) while Two Choices stays near 12 (11.63 -> 11.90 -> 12.03). Overload *count* scales with n, but overload *percentage* stays near the theoretical ~30.3% for Random Assignment.
- **Higher workload (Exp 4, lambda=100):** both max loads increase in absolute terms; overload percentage becomes small for Random Assignment (2.53%) because threshold 120 is 2 SDs above mean (SD~9.95), and Two Choices reaches 0.00% overloaded in these 30 trials.
- **Theory agreement:** simulated Random Assignment overload % closely matches exact binomial expectation in all experiments (within 0.34 pp).
- **Chernoff limitation:** the single-server Chernoff upper bound is loose but finite (0.829 / 0.153); the union bound over n servers saturates at 1.0 for these parameters, so it gives no useful upper bound on "any server overloaded" here. The exact binomial tail is the informative Random Assignment reference.

## 7. Operational trade-offs (qualitative, not simulated)
- Random Assignment: 1 server selection, no load comparison/coordination.
- Power of Two Choices: 2 selections and access to both loads; better balance but needs load information.
- Stale load information can degrade two-choice decisions.
- Unequal job sizes mean job count is an imperfect proxy for real resource utilization.
- More accurate/global load information may add coordination/communication overhead.

## 8. Limitations / unresolved issues
- Model assumes equal-sized jobs, identical servers, no job completion/service time, no failures, no network delay, no stale-load effects, no real CPU/memory measurement. This is a simulation, not a real cloud benchmark.
- 30 trials give stable means for this model but are not a proof of asymptotic behavior; results are reported as simulation evidence.
- Power of Two Choices uses with-replacement sampling (documented; matches implementation). It does not always prevent overload.
- `theoretical_baselines.csv`/Chernoff are Random Assignment only.
- Static type checker (pyright-style diagnostics) reports pandas typing noise in `simulation.py`; runtime behavior, unit tests, and execution are verified.

## 9. Deliverables produced
- Audit report: this file.
- Updated source: `simulation.py`.
- Updated tests: `tests/test_simulation.py` (13 tests, passing).
- Raw CSV: `results/raw_results.csv` (also `results/trial_results.csv`).
- Summary CSV: `results/summary_results.csv` (also `results/results.csv`).
- Analytical CSV: `results/analytical_results.csv` (also `results/theoretical_baselines.csv`).
- Plots: `results/maximum_load.png`, `results/load_distribution.png`, `results/overload_comparison.png`, `results/analytical_vs_simulation.png`.
- README updated: `README.md`.
- This root summary: `AUDIT_AND_RESULTS.md`.
