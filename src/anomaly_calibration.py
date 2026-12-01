"""Run the Phase 05B experiment in explicit pre-freeze and post-freeze steps."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import pandas as pd

from alert_diagnostics import diagnostics
from calibration_datasets import prepare
from anomaly_detection_engine import run_scenario
from anomaly_detector_v2 import run_candidates
from detector_comparison import evaluate_versions, tables_v1, tables_v2
from holdout_evaluation import guard_split, verify
from kpi_engine import ROOT, hash_file, save

EXP='config/detector_experiment.json'; DET='config/anomaly_detection_config_v2.json'
FREEZE='logs/detector_v2_frozen.json'
FILES=[EXP,DET,'docs/anomaly_calibration_methodology.md','docs/alert_prioritization_policy.md',
       *[f'src/{n}.py' for n in ('anomaly_calibration','calibration_datasets','anomaly_detector_v2','materiality_filter',
          'incident_prioritization','detector_comparison','holdout_evaluation')],
       'logs/anomaly_detector_frozen.sha256','logs/detector_v2_calibration_selection.json']


def load(path): return json.loads(path.read_text())

def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')


def save_v2(folder,run):
    for key in ('availability','signals','candidates','incidents','actionable'):
        frame=pd.DataFrame(run[key]); save(frame,folder/f'{key}.csv')


def split_runs(root,split,candidates):
    t=perf_counter(); guard_split(root,split,root/FREEZE if split=='holdout' else None)
    dest,meta,labels_path=prepare(root,root,split)
    # Detection runs before the evaluator opens labels. Neither detector receives their location.
    v1_root=dest/'detector_v1'; v1=run_scenario(f'calibration_{split}_v1',dest/'inputs/kpis',meta,root,v1_root)
    v1_path=v1_root/'data/processed/anomalies'/v1['scenario']
    original=tables_v1(v1_path)
    config=load(root/DET); exp=load(root/EXP)
    variants=run_candidates(dest/'inputs/kpis',meta,config,candidates,split)
    labels=pd.read_csv(labels_path)
    metrics,matches=evaluate_versions(labels,{'detector_v1':original,**{n:tables_v2(v) for n,v in variants.items()}},exp['maximum_delay_days'])
    metrics.insert(0,'split',split); matches.insert(0,'split',split)
    save(metrics,dest/'comparison_metrics.csv'); save(matches,dest/'event_matches.csv')
    dates=sorted(original[0].date.unique()); per_day=[]
    for name in candidates:
        daily=pd.Series([r['date'] for r in variants[name]['actionable']],dtype='str').value_counts().reindex(dates,fill_value=0)
        critical_ids={r['incident_id'] for r in variants[name]['incidents'] if r['severity']=='CRITICAL'}
        review_ids={r['incident_id'] for r in variants[name]['actionable']}
        if not critical_ids<=review_ids:
            raise ValueError('Critical incident lost')
        per_day.append(dict(candidate=name,signals=len(variants[name]['signals']),candidates=len(variants[name]['candidates']),
            incidents=len(variants[name]['incidents']),actionable=len(variants[name]['actionable']),critical_incidents=len(critical_ids),
            critical_preserved=len(critical_ids & review_ids),daily_mean=float(daily.mean()),daily_peak=int(daily.max()),
            days_with_review=int(daily.gt(0).sum()),days_at_least_three=int(daily.ge(3).sum())))
    seconds=round(perf_counter()-t,3)
    metadata=dict(split=split,seed=meta['synthetic_seed'],quality_gate={s['source']:s['gate'] for s in meta['quality_sources']},
                  input_hashes=meta['source_hashes'],label_sha256=hash_file(labels_path),seconds=seconds,detector_v1=v1,variants=per_day)
    dump(dest/'experiment_run.json',metadata)
    return dest,metrics,variants,metadata


def select(metrics,summary,settings):
    incidents=metrics.loc[metrics.unit.eq('incident')&metrics.detector.ne('detector_v1')].copy()
    daily={r['candidate']:r['daily_mean'] for r in summary}
    incidents['daily_mean']=incidents.detector.map(daily)
    incidents['meets_constraints']=incidents.coverage.ge(settings['minimum_coverage'])&incidents.daily_mean.le(settings['maximum_actionable_daily_mean'])
    return incidents.sort_values(['meets_constraints','f1','recall','precision','daily_mean','detector'],
        ascending=[False,False,False,False,True,True])


def calibrate(root):
    t=perf_counter()
    if (root/FREEZE).exists() or (root/'tests/fixtures/calibration_labels/holdout_labels.csv').exists():
        raise ValueError('Do not recalibrate after holdout freeze. Start a new independent experiment instead.')
    d=diagnostics(root)
    settings=load(root/EXP); cfg=load(root/DET)
    stage,_,runs,dev=split_runs(root,'development',list(cfg['candidates']))
    # Keep one development example and the complete metrics for all trial profiles.
    save_v2(stage/'detector_v2_example',runs['seasonal_balanced']); del runs
    stage,metrics,runs,cal=split_runs(root,'calibration',list(cfg['candidates']))
    ordered=select(metrics,cal['variants'],settings['selection'])
    winner=ordered.iloc[0].detector
    cfg['selected_candidate']=winner; dump(root/DET,cfg)
    save(ordered,stage/'candidate_ranking.csv')
    save_v2(stage/'detector_v2',runs[winner]); del runs
    summary=dict(selected=winner,selection_rule='constraints then incident F1, recall, precision, daily volume, name',
        any_meets_constraints=bool(ordered.meets_constraints.any()),diagnostics=d,development=dev,calibration=cal,
        calibration_seconds=round(perf_counter()-t,3))
    dump(root/'logs/detector_v2_calibration_selection.json',summary)
    dump(root/FREEZE,dict(version='detector_v2',selected=winner,sha256={p:hash_file(root/p) for p in FILES}))
    print(json.dumps({k:summary[k] for k in ('selected','any_meets_constraints','calibration_seconds')},indent=2))


def holdout(root):
    t=perf_counter(); f=verify(root,root/FREEZE)
    winner=f['selected']
    stage,metrics,runs,meta=split_runs(root,'holdout',[winner]); save_v2(stage/'detector_v2',runs[winner])
    cfg=load(root/DET)
    phase04=load(root/'logs/kpi_engine_run.json')
    prod=next(r for r in phase04['scenarios'] if r['scenario']=='production')
    shadow=run_candidates(root/'data/processed/kpis/production',prod,cfg,[winner],'production_shadow')[winner]
    save_v2(root/'data/processed/calibration/production_shadow/detector_v2',shadow)
    if any(r['source'] in ('ga4_daily','google_ads_daily') for r in shadow['candidates']):
        raise ValueError('A blocked source generated a production candidate')
    verify(root,root/FREEZE)
    original=load(root/'logs/detector_v2_calibration_selection.json')
    summary=dict(**original,holdout=meta,holdout_freeze_sha256=hash_file(root/FREEZE),
                 production_shadow={k:len(v) for k,v in shadow.items()})
    from calibration_report import render
    render(root,summary)
    summary['holdout_and_reporting_seconds']=round(perf_counter()-t,3)
    summary['total_seconds']=round(summary['calibration_seconds']+summary['holdout_and_reporting_seconds'],3)
    dump(root/'logs/anomaly_calibration_run.json',summary)
    print(metrics.to_string(index=False)); print('Elapsed (s):',summary['total_seconds'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['calibrate','holdout']); args=p.parse_args()
    (calibrate if args.stage=='calibrate' else holdout)(ROOT)
