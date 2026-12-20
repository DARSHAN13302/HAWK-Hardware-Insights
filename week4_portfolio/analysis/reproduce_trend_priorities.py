#!/usr/bin/env python3
"""Reproduce the portfolio trend priority scores from analyst-assigned 1–5 ratings."""
from pathlib import Path
import csv
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "trend_priority_register.csv"
BALANCED = [20,20,20,15,15,10]
RESILIENCE = [15,20,15,10,20,20]
COLS = ["Performance_Efficiency_1to5","Reliability_Safety_1to5","Market_Adoption_Economics_1to5","Innovation_Effectiveness_1to5","Energy_Resource_Sustainability_1to5","Supply_Chain_Resilience_1to5"]
def score(row, weights):
    if sum(weights) != 100: raise ValueError("Weights must sum to 100")
    vals=[int(row[c]) for c in COLS]
    if any(v<1 or v>5 for v in vals): raise ValueError("Ratings must be in 1..5")
    return round(sum(w*v/5 for w,v in zip(weights,vals)),1)
def main():
    with DATA.open(newline="",encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
    if not rows: raise ValueError("No trend rows")
    print("WEEK 4 PORTFOLIO — analyst judgement index, not a measured market score")
    for label, weights in [("Balanced",BALANCED),("Resilience-first",RESILIENCE)]:
        print("\n"+label)
        ranked=sorted(((score(r,weights),r["Trend"]) for r in rows), reverse=True)
        for i,(s,name) in enumerate(ranked,1): print(f"{i}. {name}: {s:.1f}/100")
if __name__=="__main__": main()
