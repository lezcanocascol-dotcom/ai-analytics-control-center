"""Frozen experiment runner with side-by-side candidate, incident and queue metrics."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import pandas as pd
from anomaly_calibration import save_v2
from anomaly_detection_engine import run_scenario
from anomaly_detector_v2 import run_candidates
from detector_comparison import assess,tables_v1,tables_v2
from holdout_evaluation import verify
from hybrid_anomaly_detector import analyze,record
from hybrid_datasets import prepare
from hybrid_v2_diagnostics import inspect
from kpi_engine import ROOT,hash_file,save

CFG='config/anomaly_detection_config_v3.json'; EXP='config/hybrid_experiment.json'; FREEZE='logs/detector_v3_frozen.json'
SELECT='logs/hybrid_calibration_selection.json'


def load(p):return json.loads(p.read_text())

def dump(p,data):p.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def frames_for(run):
    a,b,c,d=tables_v2(run)
    return a,b,c,d


def compare(labels,versions,delay,split):
    rows=[]; matches=[]; critical=[]; detail={}
    severe=labels.loc[labels.intensity.isin(['HIGH','CRITICAL'])]
    for name,tables in versions.items():
        metrics,per=assess(labels,*tables,delay)
        days=tables[0].date.nunique()
        for r in metrics:
            r['all_case_detection']=r['true_positives']/r['expected'];r['daily_volume']=r['volume']/days
        rows.extend(dict(split=split,detector=name,**r) for r in metrics)
        matches.extend(dict(split=split,detector=name,**r) for r in per);detail[name]=pd.DataFrame(per)
        a,b,inc,q=tables
        severe_metrics,_=assess(severe,*tables,delay)
        escalated=q.loc[q.severity.eq('CRITICAL')]
        escalated_metrics,_=assess(severe,a,b,inc,escalated,delay)
        critical.extend(dict(split=split,detector=name,scope=scope,**r) for scope,r in
                        [('critical_labels_'+r['unit'],r) for r in severe_metrics]+[('critical_queue_only',escalated_metrics[-1])])
    main={k:v for k,v in detail.items() if k in ('detector_v1','detector_v2') or k.startswith('detector_v3')}
    common=set.intersection(*(set(f.loc[f.unit.eq('alert')&f.evaluable,'event_id']) for f in main.values()))
    common_labels=labels.loc[labels.event_id.isin(common)]; common_rows=[]
    families=set(tuple(x) for x in common_labels[['kpi_id','source','segment']].itertuples(index=False,name=None))
    for name in main:
        a,b,c,q=versions[name]
        mask=[tuple(x) in families for x in b[['kpi_id','source','segment']].itertuples(index=False,name=None)]
        b=b.loc[mask]; ids=set(b.incident_id)
        scoped=(a,b,c.loc[c.incident_id.isin(ids)],q.loc[q.incident_id.isin(ids)])
        summary,_=assess(common_labels,*scoped,delay)
        common_rows.extend(dict(split=split,detector=name,**r) for r in summary)
    return [pd.DataFrame(x) for x in (rows,matches,critical,common_rows)]


def split(root,name,variants,compare_all=True):
    start=perf_counter(); config=load(root/CFG); exp=load(root/EXP)
    if name=='holdout':verify(root,root/FREEZE)
    dest,meta,label_path=prepare(root,name,exp)
    kpis=dest/'inputs/kpis'
    hybrid=analyze(kpis,meta,config,variants,name)
    versions={f'detector_v3_{v}':frames_for(r) for v,r in hybrid.items()}
    prior={}
    if compare_all:
        a=run_scenario(f'hybrid_{name}_v1',kpis,meta,root,dest/'detector_v1')
        folder=dest/'detector_v1/data/processed/anomalies'/a['scenario'];versions['detector_v1']=tables_v1(folder)
        c2=load(root/'config/anomaly_detection_config_v2.json'); v2id=c2['selected_candidate']
        r2=run_candidates(kpis,meta,c2,[v2id],f'hybrid_{name}')[v2id];save_v2(dest/'detector_v2',r2)
        versions['detector_v2']=tables_v2(r2);prior['detector_v1_run_id']=a['run_id']
    labels=pd.read_csv(label_path)
    tables=compare(labels,versions,exp['maximum_delay_days'],name)
    for filename,frame in zip(('metrics','event_matches','critical_metrics','common_case_metrics'),tables):save(frame,dest/f'{filename}.csv')
    burden={}
    for detector,(avail,candidates,inc,queue) in versions.items():
        calendar=sorted(avail.date.unique()); dates=queue.date.value_counts().reindex(calendar,fill_value=0)
        critical=set(inc.loc[inc.severity.eq('CRITICAL'),'incident_id'])
        retained=critical&set(queue.incident_id)
        burden[detector]=dict(candidates=len(candidates),incidents=len(inc),actionable=len(queue),critical=len(critical),critical_preserved=len(retained),
              daily_mean=float(dates.mean()),daily_peak=int(dates.max()),zero_review_days=int(dates.eq(0).sum()))
        save(dates.rename('reviews').rename_axis('date').reset_index(),dest/f'daily_{detector}.csv')
    run=dict(split=name,seed=meta['seed'],label_sha256=hash_file(label_path),raw_hashes=meta['source_hashes'],
        quality_run_id=meta['quality_run_id'],kpi_run_id=meta['run_id'],gates={s['source']:s['gate'] for s in meta['quality_sources']},
        burden=burden,seconds=round(perf_counter()-start,3),**prior)
    dump(dest/'run.json',run)
    return dest,tables,hybrid,run


def calibrate(root):
    start=perf_counter()
    if (root/FREEZE).exists() or (root/'tests/fixtures/hybrid_labels/holdout.csv').exists():raise ValueError('Holdout already frozen; do not recalibrate')
    diagnostic=inspect(root,root/'data/processed/hybrid/v2_stage_diagnostic.csv')
    cfg=load(root/CFG); variants=list(cfg['variants'])
    stage,_,runs,dev=split(root,'development',variants,False);record(runs['balanced'],stage/'detector_v3_example');del runs
    stage,tables,runs,cal=split(root,'calibration',variants,True)
    m,_,crit,_=tables; rank=[]; w=cfg['selection']
    for v in variants:
        key='detector_v3_'+v; r=m.loc[m.detector.eq(key)&m.unit.eq('incident')].iloc[0]; q=cal['burden'][key]
        critical=crit.loc[crit.detector.eq(key)&crit.scope.eq('critical_labels_incident')].iloc[0]
        utility=sum(w[k]*x for k,x in dict(critical_recall_weight=0 if pd.isna(critical.recall) else critical.recall,
            recall_weight=0 if pd.isna(r.recall) else r.recall,f1_weight=0 if pd.isna(r.f1) else r.f1,coverage_weight=r.coverage,
            burden_weight=1/(1+q['daily_mean']/w['daily_target']),delay_weight=0 if pd.isna(r.mean_delay_days) else 1/(1+r.mean_delay_days)).items())
        rank.append(dict(candidate=v,utility=utility,critical_recall=critical.recall,recall=r.recall,precision=r.precision,f1=r.f1,
            coverage=r.coverage,daily_mean=q['daily_mean'],mean_delay=r.mean_delay_days))
    ordered=pd.DataFrame(rank).sort_values(['utility','candidate'],ascending=[False,True]);chosen=ordered.iloc[0].candidate
    save(ordered,stage/'rank.csv');record(runs[chosen],stage/'detector_v3');cfg['selected']=chosen;dump(root/CFG,cfg)
    selection=dict(selected=chosen,development=dev,calibration=cal,v2_diagnostic=diagnostic,calibration_seconds=round(perf_counter()-start,3))
    dump(root/SELECT,selection)
    names=[CFG,EXP,SELECT,'docs/detector_v3_evaluation.md','logs/anomaly_detector_frozen.sha256','logs/detector_v2_frozen.json',
        *[str(p.relative_to(root)) for p in (root/'src').glob('*.py') if p.stem.startswith(('hybrid_','hierarchical_','persistent_','evidence_validation','incident_lifecycle'))]]
    dump(root/FREEZE,dict(selected=chosen,sha256={p:hash_file(root/p) for p in sorted(names)}))
    print(ordered.to_string(index=False),flush=True)


def holdout(root):
    start=perf_counter(); f=verify(root,root/FREEZE); winner=f['selected']
    dest,tables,runs,run=split(root,'holdout',[winner],True);record(runs[winner],dest/'detector_v3')
    config=load(root/CFG); p=next(x for x in load(root/'logs/kpi_engine_run.json')['scenarios'] if x['scenario']=='production')
    prod=analyze(root/'data/processed/kpis/production',p,config,[winner],'production_shadow')[winner]
    record(prod,root/'data/processed/hybrid/production_shadow/detector_v3')
    if any(r['source'] in ('ga4_daily','google_ads_daily','ga4_daily+crm_subscriptions','google_ads_daily+meta_ads_daily') for r in prod['candidates']):
        raise ValueError('Blocked production source contributed')
    verify(root,root/FREEZE); audit=dict(**load(root/SELECT),holdout=run,freeze_sha256=hash_file(root/FREEZE),
        production_shadow={k:len(v) for k,v in prod.items()})
    from hybrid_report import render
    render(root,audit,tables)
    audit['holdout_and_reporting_seconds']=round(perf_counter()-start,3)
    audit['total_seconds']=round(audit['calibration_seconds']+audit['holdout_and_reporting_seconds'],3)
    dump(root/'logs/hybrid_detection_run.json',audit)
    print(tables[0].to_string(index=False),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['calibrate','holdout']);a=p.parse_args()
    (calibrate if a.stage=='calibrate' else holdout)(ROOT)
