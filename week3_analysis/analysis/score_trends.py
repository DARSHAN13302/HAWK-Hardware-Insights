#!/usr/bin/env python3
"""Reproduce the Week 3 trend-priority scorecard from transparent 1-5 ratings."""
from pathlib import Path
import csv
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "trend_scorecard.csv"
WEIGHTS = {
    "Performance_Efficiency_1to5": 20,
    "Reliability_Safety_1to5": 20,
    "Market_Adoption_Economics_1to5": 20,
    "Innovation_Effectiveness_1to5": 15,
    "Energy_Resource_Sustainability_1to5": 15,
    "Supply_Chain_Resilience_1to5": 10,
}
ALT_WEIGHTS = {
    "Performance_Efficiency_1to5": 15,
    "Reliability_Safety_1to5": 20,
    "Market_Adoption_Economics_1to5": 15,
    "Innovation_Effectiveness_1to5": 10,
    "Energy_Resource_Sustainability_1to5": 20,
    "Supply_Chain_Resilience_1to5": 20,
}

def score(row, weights):
    total_weight = sum(weights.values())
    if total_weight != 100:
        raise ValueError("Weights must sum to 100")
    total = 0.0
    for col, weight in weights.items():
        value = int(row[col])
        if value < 1 or value > 5:
            raise ValueError(f"{col} must be between 1 and 5")
        total += weight * value / 5
    return round(total, 1)

def main():
    with DATA.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("No scorecard rows found")
    results = []
    for row in rows:
        results.append((row["Trend_ID"], row["Trend"], score(row, WEIGHTS), score(row, ALT_WEIGHTS)))
    print("WEEK 3 TREND PRIORITY — judgement-based index, not a measured performance score")
    print("Balanced weights: 20,20,20,15,15,10; resilience-first: 15,20,15,10,20,20")
    print("\nBalanced ranking")
    for i, (_, name, s, _) in enumerate(sorted(results, key=lambda x:x[2], reverse=True), 1):
        print(f"{i}. {name}: {s}/100")
    print("\nResilience-first ranking")
    for i, (_, name, _, s) in enumerate(sorted(results, key=lambda x:x[3], reverse=True), 1):
        print(f"{i}. {name}: {s}/100")
    print("\nInterpretation: scores summarize analyst-assigned 1–5 ratings. They are prioritization aids, not market forecasts or product certifications.")

if __name__ == "__main__":
    main()
