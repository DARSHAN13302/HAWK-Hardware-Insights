#!/usr/bin/env python3
"""Create optional visual summaries from HAWK output. Requires matplotlib."""
import csv, sys
from pathlib import Path
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parents[1]
IN=HERE/'outputs/device_scorecard.csv'; OUT=HERE/'outputs/plots'; OUT.mkdir(parents=True,exist_ok=True)
if not IN.exists(): raise SystemExit('Run src/hawk_analyzer.py first.')
with IN.open(newline='',encoding='utf-8') as f: rows=list(csv.DictReader(f))
classes=sorted(set(r['device_class'] for r in rows))
# Chart 1: multi-profile component comparison for each class.
for cls in classes:
    rr=sorted([r for r in rows if r['device_class']==cls],key=lambda x:x['device_id'])
    names=[r['device_id'] for r in rr]; x=list(range(len(names))); width=.2
    fig,ax=plt.subplots(figsize=(9,4.8))
    for j,(key,label) in enumerate([('performance_index','Performance'),('energy_efficiency_index','Energy efficiency'),('reliability_index','Reliability')]):
        vals=[float(r[key]) for r in rr]
        ax.bar([i+(j-1)*width for i in x],vals,width,label=label)
    ax.set_title(f'HAWK dimension scorecard — {cls}')
    ax.set_ylabel('Class-relative index (0–100)'); ax.set_xticks(x,names); ax.set_ylim(0,105)
    ax.grid(axis='y',alpha=.25); ax.legend(ncols=3,loc='upper center')
    fig.tight_layout(); fig.savefig(OUT/f'{cls.lower()}_dimension_scores.png',dpi=180); plt.close(fig)
# Chart 2: trade-off scatter in separate class panels (never mix normalized cohorts).
fig,axes=plt.subplots(1,len(classes),figsize=(5.2*len(classes),4.6),squeeze=False)
for idx,cls in enumerate(classes):
    ax=axes[0][idx]; rr=[r for r in rows if r['device_class']==cls]
    ax.scatter([float(r['performance_index']) for r in rr],[float(r['reliability_risk_index']) for r in rr],s=75)
    for r in rr: ax.annotate(r['device_id'],(float(r['performance_index']),float(r['reliability_risk_index'])),xytext=(4,4),textcoords='offset points',fontsize=8)
    ax.set_title(cls); ax.set_xlabel('Performance index'); ax.set_ylabel('Risk index (lower is better)')
    ax.set_xlim(-5,105); ax.set_ylim(-5,105); ax.grid(alpha=.25)
fig.suptitle('Performance versus relative risk — compared within each device class'); fig.tight_layout()
fig.savefig(OUT/'performance_vs_risk_by_class.png',dpi=180); plt.close(fig)
# Chart 3: rank sensitivity across the four policy profiles.
with (HERE/'outputs/profile_rankings.csv').open(newline='',encoding='utf-8') as f: ranks=list(csv.DictReader(f))
profile_order=['balanced','performance','efficiency','reliability_first']
fig,axes=plt.subplots(1,len(classes),figsize=(5.2*len(classes),4.6),squeeze=False)
for idx,cls in enumerate(classes):
    ax=axes[0][idx]
    class_rows=[r for r in ranks if r['device_class']==cls]
    devices=sorted(set(r['device_id'] for r in class_rows))
    for did in devices:
        vals=[]
        for profile in profile_order:
            match=[r for r in class_rows if r['device_id']==did and r['profile']==profile]
            vals.append(int(match[0]['rank']))
        ax.plot(range(len(profile_order)),vals,marker='o',label=did)
    ax.set_xticks(range(len(profile_order)),['Balanced','Performance','Efficiency','Reliability'],rotation=20)
    ax.set_ylabel('Rank (1 = best)'); ax.set_title(cls); ax.invert_yaxis(); ax.grid(alpha=.25)
    ax.legend(fontsize=7,ncols=2)
fig.suptitle('Ranking sensitivity to decision-profile weights'); fig.tight_layout()
fig.savefig(OUT/'profile_sensitivity.png',dpi=180); plt.close(fig)
print('Charts written to',OUT)
