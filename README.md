# Load Balancing in Cloud Computing

A small, reproducible simulation comparing two randomized load-balancing
strategies:

- **Random Assignment:** every job goes to one uniformly random server.
- **Power of Two Choices:** every job samples two servers and goes to the less
  loaded one.

The project is intentionally static: one fixed experiment, one command, four
CSV outputs, and four figures. There is no command-line input and no package
installation.

## Project layout

```text
.
├── Makefile
├── README.md
├── requirements.txt
├── loadbalancing/
│   ├── config.py       fixed workload settings
│   ├── simulation.py   allocation algorithms and trials
│   ├── analysis.py     theoretical baselines and comparison
│   ├── reporting.py    CSV writing, console output, plots
│   └── __main__.py     runs the fixed experiment
└── results/
    ├── raw_results.csv
    ├── summary_results.csv
    ├── comparison_results.csv
    ├── analytical_results.csv
    └── four PNG figures
```

## Fixed experiment

For every configuration, 30 independent trials are run with base seed `42`.

| Experiment | Servers | Jobs | Average load | Overload threshold |
|---|---:|---:|---:|---:|
| Experiment 1 | 50 | 500 | 10 | 12 |
| Experiment 2 | 100 | 1000 | 10 | 12 |
| Experiment 3 | 500 | 5000 | 10 | 12 |
| Experiment 4 | 100 | 10000 | 100 | 120 |

A server is overloaded when its load is at least `ceil(1.2 * m / n)`.

## Run

```bash
make setup
make run
```

Then open `results/`.

`make run` also runs `make setup`, so it works on a fresh checkout.

## Mathematical model

Let `n` be the number of servers and `m` the number of jobs.

### Random Assignment

Each job independently selects one server with probability `1/n`. Therefore,
the load of a fixed server is

```text
L_i ~ Binomial(m, 1/n)
```

with mean `m/n`, variance `m/n * (1 - 1/n)`, and standard deviation
`sqrt(m/n * (1 - 1/n))`.

The probability that a fixed server has load at least `T` is computed exactly
with a stable binomial tail:

```text
P(L_i >= T) = sum_{k=T}^{m} C(m, k) (1/n)^k (1 - 1/n)^(m-k)
```

Chernoff and union bounds are also reported for this one-choice model.

The maximum load is described by the maximum of `n` such binomial variables.
Its expected value grows roughly like

```text
m/n + sqrt(2 * (m/n) * ln(n))
```

for the configurations studied here.

### Power of Two Choices

For each job, choose two servers independently and uniformly, then place the
job on the less loaded one. Ties are broken uniformly.

Two independent choices reduce the maximum load from roughly
`m/n + Theta(sqrt((m/n) log n))` to roughly

```text
m/n + Theta(log log n)
```

which is the main theoretical reason the second strategy performs better.

## Results

Mean maximum load across 30 trials:

| Experiment | Random | Two choices | Improvement |
|---|---:|---:|---:|
| 1 | 18.10 | 11.63 | 35.7% |
| 2 | 18.70 | 11.90 | 36.4% |
| 3 | 20.63 | 12.03 | 41.7% |
| 4 | 125.17 | 101.83 | 18.6% |

Mean overloaded-server percentage:

| Experiment | Random | Two choices |
|---|---:|---:|
| 1 | 29.87% | 2.13% |
| 2 | 30.07% | 2.23% |
| 3 | 30.55% | 2.53% |
| 4 | 2.53% | 0.00% |

### Figures

![Maximum load](results/maximum_load.png)

![Load distribution](results/load_distribution.png)

![Overload comparison](results/overload_comparison.png)

![Analytical comparison](results/analytical_vs_simulation.png)

## Output files

| File | Contents |
|---|---|
| `raw_results.csv` | One row per trial and algorithm. |
| `summary_results.csv` | Means and standard deviations across trials. |
| `comparison_results.csv` | Both algorithms side by side per experiment. |
| `analytical_results.csv` | Binomial and Chernoff baselines for Random Assignment. |
| `*.png` | Four figures used in the report. |

The summary uses means across trials and sample standard deviations
(`ddof=1`). The per-trial `load_std_dev` is first computed across servers and
then summarized across trials.

## Reproducibility

- `TRIALS = 30`
- `BASE_SEED = 42`
- Seeds are derived deterministically from experiment, trial, and algorithm.
- No wall-clock time, network access, or randomness outside the seeded RNG is
  used.
- Outputs are written to `results/` every run.

## Limitations

- The workload is static and synthetic.
- All jobs have equal cost.
- Network and scheduler overheads are ignored.
- Power of Two Choices is compared by simulation only; the analytical bounds
  in this project apply to Random Assignment.
