# Week 3 – Hardware Trends Analysis Support Package

Primary deliverable: `Analysis_Evaluation_Report.docx`.

## Reproduce the weighted scoring
Requires Python 3.9+; no third-party packages are required. From this folder run:

```bash
python analysis/score_trends.py
```

The script reads `data/trend_scorecard.csv`, validates the rating range and weight totals, and prints rankings under the balanced and resilience-first weighting profiles. The ratings are analyst judgements based on the evidence register; they are not laboratory benchmark scores or market forecasts.

## Contents
- `data/trend_scorecard.csv`: five trend ratings, evidence confidence and caveats.
- `data/market_indicators.csv`: selected current market and sector indicators with data type and source note.
- `data/source_register.csv`: source titles, dates, URLs and interpretation caveats.
- `figures/`: report figures.
- `analysis/score_trends.py`: reproducible weighted score calculation.
- `SUBMISSION_DESCRIPTION.txt`: portal description.

## Data integrity
Forecasts, estimates, historical observations, standards capabilities and vendor-reported claims are differentiated in the report. The comparative score is a structured decision-support judgement, not an objective technology rating. Re-score it when better independent evidence becomes available.
