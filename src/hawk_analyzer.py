#!/usr/bin/env python3
"""HAWK v2.0: Hardware Analytics & Watchdog Kit.

Standard-library analyzer. It aggregates repeated test runs, normalizes metrics
within device class, calculates transparent screening indices, and exports CSVs.
All scores are cohort-relative, not certified hardware ratings or failure probabilities.
"""
from __future__ import annotations
import argparse, csv, json, math, os, statistics, sys
from collections import defaultdict
from pathlib import Path

RUN_REQUIRED = [
    'run_id','device_id','device_class','source_type','workload_id','benchmark_version',
    'ambient_temp_c','cpu_score','memory_bandwidth_gbps','storage_read_mbps',
    'sustained_cpu_score','idle_power_w','load_power_w','peak_temp_c',
    'throttle_events_per_30min','stress_errors_per_100'
]
NUMERIC = [
    'ambient_temp_c','cpu_score','memory_bandwidth_gbps','storage_read_mbps',
    'sustained_cpu_score','idle_power_w','load_power_w','peak_temp_c',
    'throttle_events_per_30min','stress_errors_per_100'
]
META_REQUIRED = ['device_id','device_class','illustrative_price_inr','source_type']

class HAWKError(ValueError):
    """Raised for invalid inputs or scoring configuration."""

def percentile(values, p):
    vals=sorted(float(x) for x in values)
    if not vals: raise HAWKError('Cannot calculate percentile of an empty list.')
    if len(vals)==1: return vals[0]
    pos=(len(vals)-1)*p/100
    lo=math.floor(pos); hi=math.ceil(pos)
    if lo==hi: return vals[lo]
    return vals[lo]+(vals[hi]-vals[lo])*(pos-lo)

def median(values):
    return float(statistics.median([float(x) for x in values]))

def normalize(values, higher_is_better=True):
    """Min-max normalize a comparable cohort to [0,100]. Equal values -> 50."""
    vals=[float(v) for v in values]
    if not vals: return []
    lo,hi=min(vals),max(vals)
    if math.isclose(lo,hi): return [50.0]*len(vals)
    if higher_is_better: return [100*(v-lo)/(hi-lo) for v in vals]
    return [100*(hi-v)/(hi-lo) for v in vals]

def read_csv(path, required, label):
    path=Path(path)
    if not path.exists(): raise HAWKError(f'{label} file not found: {path}')
    with path.open(newline='',encoding='utf-8-sig') as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames: raise HAWKError(f'{label} CSV has no header.')
        missing=[c for c in required if c not in reader.fieldnames]
        if missing: raise HAWKError(f'{label} CSV missing columns: {", ".join(missing)}')
        rows=list(reader)
    if not rows: raise HAWKError(f'{label} CSV contains no data rows.')
    return rows

def load_inputs(run_path, meta_path):
    runs=read_csv(run_path,RUN_REQUIRED,'Run data')
    metadata=read_csv(meta_path,META_REQUIRED,'Metadata')
    meta={}
    for r in metadata:
        did=r['device_id'].strip()
        if not did or did in meta: raise HAWKError(f'Duplicate or blank device_id in metadata: {did!r}')
        try: price=float(r['illustrative_price_inr'])
        except (TypeError,ValueError): raise HAWKError(f'Invalid price for {did}.')
        if price<=0: raise HAWKError(f'Price must be positive for {did}.')
        meta[did]={'device_class':r['device_class'].strip(),'price':price,'source_type':r['source_type'].strip()}
    grouped=defaultdict(list)
    for row in runs:
        did=row['device_id'].strip()
        if did not in meta: raise HAWKError(f'No metadata row for device_id {did!r}.')
        if row['device_class'].strip()!=meta[did]['device_class']:
            raise HAWKError(f'Device class mismatch for {did}.')
        if not row['source_type'].strip(): raise HAWKError(f'Missing source_type for {did}.')
        if row['source_type'].strip().upper()!=meta[did]['source_type'].upper():
            raise HAWKError(f'Source provenance mismatch for {did}.')
        parsed=dict(row)
        for key in NUMERIC:
            try: parsed[key]=float(row[key])
            except (TypeError,ValueError): raise HAWKError(f'Invalid numeric field {key!r} for run {row.get("run_id","?")}.')
            if not math.isfinite(parsed[key]): raise HAWKError(f'Non-finite numeric field {key!r} for {did}.')
        for key in ['cpu_score','memory_bandwidth_gbps','storage_read_mbps','sustained_cpu_score','idle_power_w','load_power_w']:
            if parsed[key] < 0: raise HAWKError(f'{key} cannot be negative for {did}.')
        for key in ['throttle_events_per_30min','stress_errors_per_100']:
            if parsed[key] < 0 or not parsed[key].is_integer(): raise HAWKError(f'{key} must be a non-negative integer for {did}.')
        grouped[did].append(parsed)
    for did, group in grouped.items():
        if len({r['run_id'] for r in group}) != len(group): raise HAWKError(f'Duplicate run_id for {did}.')
        if len({r['workload_id'] for r in group}) != 1: raise HAWKError(f'Mixed workload_id values for {did}.')
        if len({r['benchmark_version'] for r in group}) != 1: raise HAWKError(f'Mixed benchmark versions for {did}.')
    return grouped,meta

def aggregate(grouped,meta,min_repeats):
    devices=[]
    for did, group in grouped.items():
        if len(group)<min_repeats:
            raise HAWKError(f'{did} has {len(group)} runs; minimum required is {min_repeats}.')
        cpu=[r['cpu_score'] for r in group]
        rec={
            'device_id':did,'device_class':meta[did]['device_class'],'source_type':meta[did]['source_type'],
            'runs':len(group),'illustrative_price_inr':meta[did]['price'],
            'workload_id':group[0]['workload_id'],'benchmark_version':group[0]['benchmark_version'],
            'median_ambient_temp_c':median([r['ambient_temp_c'] for r in group]),
            'median_cpu_score':median(cpu),'cpu_q1':percentile(cpu,25),'cpu_q3':percentile(cpu,75),
            'cpu_iqr':percentile(cpu,75)-percentile(cpu,25),
            'cpu_cv_pct':(statistics.stdev(cpu)/statistics.mean(cpu)*100 if len(cpu)>1 and statistics.mean(cpu)!=0 else 0.0),
            'median_memory_bandwidth_gbps':median([r['memory_bandwidth_gbps'] for r in group]),
            'median_storage_read_mbps':median([r['storage_read_mbps'] for r in group]),
            'median_sustained_cpu_score':median([r['sustained_cpu_score'] for r in group]),
            'sustained_retention_pct':median([r['sustained_cpu_score']/r['cpu_score']*100 for r in group if r['cpu_score']>0]),
            'median_idle_power_w':median([r['idle_power_w'] for r in group]),
            'median_load_power_w':median([r['load_power_w'] for r in group]),
            'energy_efficiency_score_per_w':median([r['sustained_cpu_score']/r['load_power_w'] for r in group if r['load_power_w']>0]),
            'median_peak_temp_c':median([r['peak_temp_c'] for r in group]),
            'median_throttle_events_per_30min':median([r['throttle_events_per_30min'] for r in group]),
            'median_stress_errors_per_100':median([r['stress_errors_per_100'] for r in group]),
            'peak_temp_iqr_c':percentile([r['peak_temp_c'] for r in group],75)-percentile([r['peak_temp_c'] for r in group],25),
        }
        devices.append(rec)
    return devices

def score_devices(devices, config):
    by_class=defaultdict(list)
    for d in devices: by_class[d['device_class']].append(d)
    pweights=config['performance_weights']; rweights=config['risk_weights']
    output=[]
    for cls, group in by_class.items():
        dimensions={
            'cpu':normalize([d['median_cpu_score'] for d in group],True),
            'memory':normalize([d['median_memory_bandwidth_gbps'] for d in group],True),
            'storage':normalize([d['median_storage_read_mbps'] for d in group],True),
            'sustained':normalize([d['median_sustained_cpu_score'] for d in group],True),
            'energy_efficiency':normalize([d['energy_efficiency_score_per_w'] for d in group],True),
            'price':normalize([d['illustrative_price_inr'] for d in group],False),
            'temperature_risk':normalize([d['median_peak_temp_c'] for d in group],True),
            'throttle_risk':normalize([d['median_throttle_events_per_30min'] for d in group],True),
            'error_risk':normalize([d['median_stress_errors_per_100'] for d in group],True),
            'variability_risk':normalize([d['cpu_cv_pct'] for d in group],True),
        }
        for i,d in enumerate(group):
            performance=sum(pweights[k]*dimensions[k][i] for k in pweights)
            risk=(rweights['temperature']*dimensions['temperature_risk'][i]+
                  rweights['throttling']*dimensions['throttle_risk'][i]+
                  rweights['stress_errors']*dimensions['error_risk'][i]+
                  rweights['run_variability']*dimensions['variability_risk'][i])
            reliability=100-risk
            energy=dimensions['energy_efficiency'][i]
            affordability=dimensions['price'][i]
            row=dict(d)
            row.update({'performance_index':performance,'energy_efficiency_index':energy,
                        'reliability_index':reliability,'reliability_risk_index':risk,
                        'affordability_index':affordability})
            band_cfg=config['risk_bands']
            if risk < band_cfg['low_max_exclusive']: band='LOW'
            elif risk < band_cfg['moderate_max_exclusive']: band='MODERATE'
            else: band='HIGH'
            row['risk_band']=band
            # attach dimension-level scores so an evaluator can audit the composite
            for key, vals in dimensions.items(): row[f'norm_{key}']=vals[i]
            output.append(row)
    # Score/rank each requested decision profile separately within each device class.
    ranked=[]
    for cls in sorted(by_class):
        class_rows=[r for r in output if r['device_class']==cls]
        for profile_name, weights in config['profiles'].items():
            if not math.isclose(sum(weights.values()),1.0,abs_tol=1e-9):
                raise HAWKError(f'Weights for profile {profile_name} must sum to 1.0.')
            vals=[]
            for r in class_rows:
                score=(weights['performance']*r['performance_index']+
                       weights['energy_efficiency']*r['energy_efficiency_index']+
                       weights['reliability']*r['reliability_index']+
                       weights['affordability']*r['affordability_index'])
                vals.append((r,score))
            vals.sort(key=lambda x:(x[1],x[0]['device_id']),reverse=True)
            for rank,(r,score) in enumerate(vals,1):
                ranked.append({'profile':profile_name,'device_class':cls,'rank':rank,
                               'device_id':r['device_id'],'overall_score':score,
                               'performance_index':r['performance_index'],
                               'energy_efficiency_index':r['energy_efficiency_index'],
                               'reliability_index':r['reliability_index'],
                               'reliability_risk_index':r['reliability_risk_index'],
                               'affordability_index':r['affordability_index'],
                               'risk_band':r['risk_band']})
    # Pareto-front marking: maximize performance, efficiency, reliability simultaneously.
    for r in output:
        objectives=[r['performance_index'],r['energy_efficiency_index'],r['reliability_index']]
        dominated=False
        for other in output:
            if other['device_class']!=r['device_class'] or other['device_id']==r['device_id']: continue
            o=[other['performance_index'],other['energy_efficiency_index'],other['reliability_index']]
            if all(a>=b-1e-9 for a,b in zip(o,objectives)) and any(a>b+1e-9 for a,b in zip(o,objectives)):
                dominated=True; break
        r['pareto_efficient']=not dominated
    return output,ranked

def write_csv(path,rows):
    if not rows: raise HAWKError('No output rows to write.')
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    keys=list(rows[0].keys())
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=keys); w.writeheader()
        for r in rows:
            w.writerow({k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items()})

def run_analysis(run_csv,metadata_csv,config_path,output_dir,profile='balanced'):
    config=json.loads(Path(config_path).read_text(encoding='utf-8'))
    if profile not in config['profiles']: raise HAWKError(f'Unknown profile {profile!r}. Choose: {", ".join(config["profiles"])}')
    grouped,meta=load_inputs(run_csv,metadata_csv)
    devices=aggregate(grouped,meta,int(config.get('minimum_repeats',3)))
    summaries,rankings=score_devices(devices,config)
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    summaries.sort(key=lambda r:(r['device_class'],r['device_id']))
    rankings.sort(key=lambda r:(r['profile'],r['device_class'],r['rank']))
    write_csv(out/'device_scorecard.csv',summaries)
    write_csv(out/'profile_rankings.csv',rankings)
    selected=[r for r in rankings if r['profile']==profile]
    log=[f'HAWK v2.0 run complete','Data rows: '+str(sum(len(v) for v in grouped.values())),
         'Devices: '+str(len(grouped)),'Device classes: '+str(len(set(m['device_class'] for m in meta.values()))),
         'Profile: '+profile,'Normalization scope: within each device class',
         'Input source types: '+', '.join(sorted(set(m['source_type'] for m in meta.values()))),
         'Outputs: device_scorecard.csv, profile_rankings.csv',
         'Warning: scores are cohort-relative screening indicators, not failure probabilities or certifications.',
         '', 'SELECTED PROFILE RANKINGS']
    for cls in sorted(set(r['device_class'] for r in selected)):
        log.append(f'[{cls}]')
        for r in selected:
            if r['device_class']==cls:
                log.append(f"{r['rank']}. {r['device_id']} | score={r['overall_score']:.2f} | risk={r['risk_band']} ({r['reliability_risk_index']:.2f}) | Pareto details in scorecard")
    (out/'execution_log.txt').write_text('\n'.join(log)+'\n',encoding='utf-8')
    print('\n'.join(log))
    return summaries,rankings

def main():
    here=Path(__file__).resolve().parents[1]
    p=argparse.ArgumentParser(description='HAWK v2.0 hardware insight analysis')
    p.add_argument('--runs',default=str(here/'data/synthetic_hardware_runs.csv'))
    p.add_argument('--metadata',default=str(here/'data/synthetic_device_metadata.csv'))
    p.add_argument('--config',default=str(here/'config/scoring_profiles.json'))
    p.add_argument('--output',default=str(here/'outputs'))
    p.add_argument('--profile',default='balanced',choices=['balanced','performance','efficiency','reliability_first'])
    a=p.parse_args()
    try: run_analysis(a.runs,a.metadata,a.config,a.output,a.profile)
    except (HAWKError,OSError,json.JSONDecodeError) as e:
        print(f'HAWK ERROR: {e}',file=sys.stderr); return 2
    return 0
if __name__=='__main__': raise SystemExit(main())
