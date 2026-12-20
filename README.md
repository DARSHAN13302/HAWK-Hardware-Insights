# HAWK v2.0 — Hardware Analytics & Watchdog Kit

**Week 2 execution prototype | Virtual Electronics & Hardware Insights Internship**

HAWK is a class-aware, repeatability-aware decision-support prototype for analysing consumer-electronics hardware. It aggregates repeated benchmark observations, measures run-to-run variability, normalizes metrics within comparable device classes, evaluates four decision profiles, and identifies Pareto-efficient configurations.

## Important data-integrity statement

The included 60 run rows (12 fictional device configurations × 5 runs) and all associated prices are **synthetic demonstration data** generated with a fixed random seed. They are not measurements of commercial products, and they must not be cited as actual device benchmark results. No physical sensors were connected during this demonstration. Replace the synthetic CSVs with properly attributed public or lab measurements before making product claims.

## Features

- Input validation for required columns, numeric fields, duplicate IDs, metadata consistency, and repeat count.
- Per-device aggregation using median, quartiles, IQR and coefficient of variation (CV).
- Separate comparison cohorts for smartphone, laptop and tablet classes.
- Transparent 0–100 Performance, Energy Efficiency, Reliability and Affordability indices.
- Four configurable decision profiles: balanced, performance, efficiency and reliability-first.
- Relative risk band and Pareto-efficiency flag.
- CSV scorecards, rankings, execution log and optional charts.
- Automated unit/integration tests using Python's standard library.

## Requirements

- Python 3.9+ for analysis and tests; no third-party packages required.
- Optional charts: `matplotlib`.

## Run from the project root

```bash
python src/hawk_analyzer.py
python src/hawk_analyzer.py --profile reliability_first
python -m unittest discover -s tests -v
```

Optional visualizations:
```bash
python -m pip install matplotlib
python src/generate_charts.py
```

To supply your own observations:
```bash
python src/hawk_analyzer.py --runs path/to/runs.csv --metadata path/to/device_metadata.csv --output outputs --profile balanced
```

Use the exact column names in `data/synthetic_hardware_runs.csv` and `data/synthetic_device_metadata.csv`. Each device needs at least three repeat runs (configurable in `config/scoring_profiles.json`). Keep benchmark name, version, test workload and device class consistent within each device's run group.

## Model summary

Performance = 0.35 CPU + 0.25 memory bandwidth + 0.15 storage throughput + 0.25 sustained CPU (each component normalized within device class).

Energy efficiency is the class-relative normalized median sustained CPU score divided by load power. Reliability risk combines class-relative peak temperature, throttle events, stress errors and CPU run-to-run CV with weights 0.35, 0.25, 0.25 and 0.15. Reliability index = 100 − risk. Affordability is the inverse-normalized illustrative price. User decision profiles combine these four indices; weights are in `config/scoring_profiles.json` and sum to 1.

All indices are cohort-relative. LOW / MODERATE / HIGH are screening bands only, not probabilities of failure, thermal safety limits or product certifications. Use manufacturer specifications and qualified test standards for formal engineering or safety decisions.

## Output files

- `outputs/device_scorecard.csv` — one row per device, metrics, normalized dimensions, risk and Pareto flag.
- `outputs/profile_rankings.csv` — rankings by class and decision profile.
- `outputs/execution_log.txt` — summary of the run.
- `outputs/plots/` — optional generated figures.

## Project structure

```text
HAWK_Hardware_Insights/
├── config/scoring_profiles.json
├── data/ (synthetic run observations + metadata + dictionary)
├── docs/ (protocol, provenance and test plan)
├── outputs/ (reproducible scorecards, rankings, test log and plots)
├── src/hawk_analyzer.py
├── src/generate_charts.py
├── tests/test_hawk_analyzer.py
└── README.md
```

## Academic / technical use

HAWK is an educational prototype. Its contribution is a reproducible analysis workflow and explicit scoring design, not validated prediction of hardware field failures. The limitations and future validation plan are documented in the Word report.
