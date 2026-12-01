"""Scan previously authorized Phase 04 KPI datasets without evaluation labels."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from anomaly_consolidation import identity, attach_ids, incidents
from anomaly_scoring import prioritize
from business_anomaly_rules import business_evidence
from cross_metric_analysis import evidence as cross_evidence
from cross_source_analysis import relations
from kpi_availability import authorize
from kpi_engine import ROOT, hash_file, save
from seasonal_baseline import history_bundle
from statistical_detectors import band, directional, effect

ADS=('google_ads_daily','meta_ads_daily'); GA='ga4_daily'; CRM='crm_subscriptions'
ALERTS='run_id scenario alert_id incident_id date source kpi_id segment observed_value expected_value lower_bound upper_bound absolute_change percentage_change detection_method statistical_score business_impact severity evidence_strength historical_sample_size source_availability anomaly_type evidence recommended_investigation status'.split()
INCIDENTS='run_id scenario incident_id date source segment severity alert_count kpis alert_ids status'.split()
EVIDENCE='run_id scenario alert_id method family expected lower upper score n first last direction detail paired_kpi paired_observed paired_expected paired_percentage_change'.split()
NATIVE={'marketing':'fact_marketing_daily.csv','digital':'fact_digital_analytics_daily.csv','business':'fact_business_daily.csv'}


def data_state(status,reason):
    if status in ('DATA_QUALITY_BLOCKED','INCOMPLETE_PERIOD') or 'FAILED' in reason or 'not authorized' in reason or 'sources not authorized' in reason.lower():
        return 'DATA_QUALITY_BLOCKED'
    return 'NOT_APPLICABLE' if status=='NOT_APPLICABLE' else 'KPI_UNAVAILABLE'


def series_daily(daily,specs,profiles,gate):
    catalog={s['kpi_id']:s for s in specs}
    for (kid,scope),data in daily.groupby(['kpi_id','scope'],sort=True):
        k=catalog[kid]
        if scope=='ALL':
            sources=k['required_sources']
        else:
            sources=[scope]+([CRM] if kid=='cac' else [])
        name='+'.join(sources)
        status=data.copy().rename(columns={'period_end':'date'})
        if not all(authorize(gate.get(s,{})) for s in sources):
            status['status']='DATA_QUALITY_BLOCKED'
            status['reason']='Sources not authorized: '+', '.join(s for s in sources if not authorize(gate.get(s,{})))
            status['value']=np.nan
        den=status.denominator if k['denominator'] else status.numerator
        status['volume']=den
        yield kid,name,scope,'{}',status


def native_series(frames,days,specs,profiles,gaps):
    for domain,frame in frames.items():
        if frame.empty:
            continue
        keys={'marketing':['campaign','country','device'],'digital':['campaign','country','device'],'business':['country']}[domain]
        candidates={s['kpi_id']:s for s in specs if s['domain']==domain and s['kpi_id'] in profiles and profiles[s['kpi_id']]['segment']}
        cols={f for k in candidates.values() for f in [k['numerator'],k['denominator']] if f}
        peers={'marketing':['conversions','clicks'],'digital':['key_events'],'business':['new_subscriptions']}[domain]
        cols=sorted(cols|set(peers))
        grouped=frame.groupby(['source',*keys,'date'],as_index=False)[cols].sum(min_count=1)
        for (source,*segment),part in grouped.groupby(['source',*keys]):
            token=json.dumps(dict(zip(keys,segment)),sort_keys=True)
            staged=part.set_index('date').reindex(days).rename_axis('date').reset_index()
            missing=staged.date.isin(gaps.get(source,[]))
            for k in candidates.values():
                n,d=k['numerator'],k['denominator']
                status=staged.copy()
                status['status']=np.where(missing,'DATA_QUALITY_BLOCKED','AVAILABLE')
                status['reason']=np.where(missing,'Known quality coverage gap','')
                denom=status[d] if d else None
                undefined=status[n].isna() | ((denom.isna()|denom.le(0)) if d else False)
                status.loc[~missing & undefined,'status']='KPI_UNAVAILABLE'
                status.loc[~missing & undefined,'reason']='Missing observation or zero ratio denominator'
                status['value']=((status[n]/denom)*k['scale'] if d else status[n]).where(status.status.eq('AVAILABLE'))
                status['volume']=denom if d else status[n]
                for p in peers: status[p]=status[p].where(~missing)
                yield k['kpi_id'],source,source,token,status,peers


def scan(kid,source,scope,segment,data,peers,config,scenario,run_id):
    days=[date.fromisoformat(x) for x in data.date]
    profile=config['profiles'].get(kid)
    values=data.value.to_numpy(dtype=float,na_value=np.nan) if 'value' in data else np.full(len(days),np.nan)
    volumes=data.volume.to_numpy(dtype=float,na_value=np.nan) if 'volume' in data else np.full(len(days),np.nan)
    statuses=data.status.tolist(); reasons=data.reason.fillna('').tolist()
    related={p:data[p].to_numpy(dtype=float,na_value=np.nan) for p in peers}
    history_spec=config['business_baseline']
    methods={name:config['methods'][name] for name in profile['methods']} if profile else {}
    result=[]; alerts=[]; all_evidence=[]; prior=[]
    for i,day in enumerate(days):
        when=day.isoformat(); obs=values[i]; status=statuses[i]; reason=reasons[i]
        volume=volumes[i]; expected=lower=upper=None
        if status!='AVAILABLE' or not np.isfinite(obs):
            state=data_state(status,reason)
        elif profile is None:
            state='NOT_APPLICABLE'; reason='No statistical profile defined for this metric/grain'
        else:
            past=dict(history_bundle(days,i,values,methods,history_spec)); main=past['business']
            if main is not None:
                expected=float(np.median(main[0]))
            # Downward movements must not be hidden merely because today's count fell.
            if np.isfinite(volume) and np.isclose(volume,obs) and main is not None:
                volume=max(volume,expected)
            if not np.isfinite(volume) or volume<profile['min_volume']:
                state='NOT_APPLICABLE'; reason='Below configured observed/baseline volume floor'
            elif not any(v is not None for v in past.values()) or (main is None and not any(past[k] is not None for k in methods)):
                state='INSUFFICIENT_HISTORY'; reason='No configured method has its minimum prior sample'
            else:
                state='NORMAL'; reason=''; found=[]; first_band=None
                for method,spec in methods.items():
                    sample=past[method]
                    if sample is None:
                        continue
                    arr,first,last=sample
                    stats=band(method,obs,arr,spec)
                    if stats is None:
                        continue
                    base,low,high,score=stats
                    if first_band is None:
                        first_band=(base,low,high)
                    direction=directional(obs,base,low,high,profile)
                    if direction:
                        found.append(dict(method=method,family='statistical',expected=base,lower=low,upper=high,
                            score=score,n=len(arr),first=first,last=last,direction=direction,detail='Prior-only statistical band crossed.'))
                if first_band:
                    expected,lower,upper=first_band
                found+=business_evidence(kid,obs,volume,main,config['business_rules'])
                found+=cross_evidence(kid,days,i,obs,main,related,config['cross_metric_rules'],history_spec)
                if not first_band and main is None:
                    state='INSUFFICIENT_HISTORY'; reason='Prior reference dispersion is degenerate'
                for direction in ('down','up'):
                    evidence=[e for e in found if e['direction']==direction]
                    if not evidence:
                        continue
                    state='ANOMALY'
                    rep=max(evidence,key=lambda e:(e['n'],e['family']=='statistical'))
                    absolute,relative=effect(obs,rep['expected'])
                    persistence=1+sum(idx>=i-config['consolidation']['history_days'] and d==direction for idx,d in prior)
                    prior.append((i,direction))
                    impact,severity,strength=prioritize(relative,volume,profile['min_volume'],persistence,
                                                         profile['impact_weight'],evidence,config['severity'])
                    example=next((e['score'] for e in evidence if e['family']=='statistical' and e['score'] is not None),None)
                    row=dict(run_id=run_id,scenario=scenario,date=when,source=source,kpi_id=kid,segment=segment,
                        observed_value=float(obs),expected_value=rep['expected'],lower_bound=rep['lower'],upper_bound=rep['upper'],
                        absolute_change=absolute,percentage_change=relative,detection_method='; '.join(e['method'] for e in evidence),
                        statistical_score=example,business_impact=impact,severity=severity,evidence_strength=strength,
                        historical_sample_size=rep['n'],source_availability='AUTHORIZED',anomaly_type=direction,
                        evidence=' '.join(dict.fromkeys(e['detail'] for e in evidence)),
                        recommended_investigation='Verify source completeness, attribution definitions, and the affected segment against the cited historical window; do not infer cause.',status='OPEN')
                    attach_ids(row,config['consolidation'])
                    alerts.append(row)
                    all_evidence.extend(dict(run_id=run_id,scenario=scenario,alert_id=row['alert_id'],**e) for e in evidence)
        result.append(dict(run_id=run_id,scenario=scenario,date=when,source=source,scope=scope,kpi_id=kid,
            segment=segment,status=state,reason=reason,observed_value=float(obs) if np.isfinite(obs) else None,
            expected_value=expected,lower_bound=lower,upper_bound=upper))
    return result,alerts,all_evidence


def run_scenario(scenario,kpi_root,phase04,root=ROOT,output_root=None):
    start=perf_counter(); root=Path(root); dest=Path(output_root or root)
    cfg_path=root/'config/anomaly_detection_config.json'; cfg=json.loads(cfg_path.read_text())
    specs=json.loads((root/'config/kpi_definitions.json').read_text())['kpis']
    kpi_root=Path(kpi_root)
    inputs={key:kpi_root/name for key,name in NATIVE.items()}
    inputs['daily']=kpi_root/'fact_kpi_daily.csv'
    hashes={k:hash_file(p) for k,p in inputs.items()}
    engine_hashes={p.name:hash_file(p) for p in root.glob('src/*.py') if p.stem in ('anomaly_detection_engine','statistical_detectors','seasonal_baseline',
        'business_anomaly_rules','cross_metric_analysis','cross_source_analysis','anomaly_scoring','anomaly_consolidation')}
    run_id=identity(scenario,phase04['run_id'],hash_file(cfg_path),hashes,engine_hashes)
    payload={key:pd.read_csv(path,keep_default_na=False,na_values=['']) for key,path in inputs.items()}
    for key,frame in payload.items():
        if len(frame) and (not frame.run_id.eq(phase04['run_id']).all() or not frame.quality_run_id.eq(phase04['quality_run_id']).all() or not frame.scenario.eq(phase04['scenario']).all()):
            raise ValueError(f'KPI scenario or gate provenance mismatch: {key}')
    gate={s['source']:s for s in phase04['quality_sources']}
    gaps=phase04['coverage_gaps']; daily=payload.pop('daily'); days=sorted(daily.period_end.unique())
    dim=pd.read_csv(root/'data/reference/dim_campaign.csv')
    countries=json.loads((root/'config/data_generation_config.json').read_text())['countries']
    if pd.date_range(days[0],days[-1]).strftime('%Y-%m-%d').tolist()!=days:
        raise ValueError('Nonconsecutive KPI calendar')
    for key,data in payload.items():
        if len(data) and not all(authorize(gate.get(s,{})) for s in data.source.unique()):
            raise ValueError(f'Blocked source embedded in native facts: {key}')
    cross=( (kid,src,src,seg,data,[]) for kid,src,seg,data in relations(payload,gate,gaps,days,dim,countries))
    top={(kid,scope):d for kid,_,scope,_,d in series_daily(daily,specs,cfg['profiles'],gate)}
    pairs={'spend':['conversions'],'sessions':['key_events'],'conversions':['clicks'],'cpa':['conversions'],'revenue':['new_subscriptions']}
    aggregate_rows=[]
    for kid,src,scope,seg,d in series_daily(daily,specs,cfg['profiles'],gate):
        d=d.sort_values('date').reset_index(drop=True)
        peers=[]
        for p in pairs.get(kid,[]):
            other=top.get((p,scope))
            if other is not None:
                by=other.set_index('date'); d[p]=d.date.map(by.value.where(by.status.eq('AVAILABLE'))); peers.append(p)
        aggregate_rows.append((kid,src,scope,seg,d,peers))
    availability=[]; alerts=[]; evidence=[]
    from itertools import chain
    for kid,src,scope,seg,d,peers in chain(aggregate_rows,native_series(payload,days,specs,cfg['profiles'],gaps),cross):
        a,b,c=scan(kid,src,scope,seg,d,peers,cfg,scenario,run_id)
        availability.extend(a); alerts.extend(b); evidence.extend(c)
    ids=[a['alert_id'] for a in alerts]
    if len(set(ids))!=len(ids):
        raise ValueError('Alert key collision')
    incident_rows=incidents(alerts)
    dest=dest/'data/processed/anomalies'/scenario
    avail=pd.DataFrame(availability)
    cols=['date','status']
    counts=avail.groupby(cols).size().unstack(fill_value=0).reset_index().assign(run_id=run_id,scenario=scenario)
    for filename,frame in [('anomaly_alerts',pd.DataFrame(alerts,columns=ALERTS)),('anomaly_incidents',pd.DataFrame(incident_rows,columns=INCIDENTS)),
                           ('anomaly_evidence',pd.DataFrame(evidence,columns=EVIDENCE)),('detection_availability',avail),('anomaly_daily_summary',counts)]:
        save(frame,dest/f'{filename}.csv')
    evaluated=avail.status.isin(['NORMAL','ANOMALY'])
    catalog_ids=set(daily.kpi_id)
    monitored=sorted(set(avail.loc[evaluated,'kpi_id']) & catalog_ids)
    return dict(scenario=scenario,run_id=run_id,kpi_run_id=phase04['run_id'],quality_run_id=phase04['quality_run_id'],input_hashes=hashes,
        monitored_kpis=monitored,not_evaluable_kpis=sorted(catalog_ids-set(monitored)),
        cross_metrics_evaluated=sorted(set(avail.loc[evaluated,'kpi_id'])-catalog_ids),
        alerts=len(alerts),incidents=len(incident_rows),severity=dict(Counter(a['severity'] for a in alerts)),
        availability={str(k):int(v) for k,v in avail.status.value_counts().items()},seconds=round(perf_counter()-start,3))


def run(root=ROOT,output_root=None):
    start=perf_counter(); dest=Path(output_root or root)
    phase04=json.loads((root/'logs/kpi_engine_run.json').read_text())
    results=[run_scenario(r['scenario'],root/'data/processed/kpis'/r['scenario'],r,root,dest) for r in phase04['scenarios']]
    report=dict(scenarios=results,total_seconds=round(perf_counter()-start,3))
    if (root/'logs/anomaly_detector_frozen.sha256').is_file():
        from anomaly_evaluation import evaluate, verify_freeze
        verify_freeze(root)
        result,stats=evaluate(root,dest)
        results.append(result); report['evaluation']=stats
    from anomaly_report import render
    render(dest,report)
    report['total_seconds']=round(perf_counter()-start,3)
    (dest/'logs').mkdir(parents=True,exist_ok=True)
    (dest/'logs/anomaly_detection_run.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-root',type=Path)
    args=p.parse_args()
    print(json.dumps(run(output_root=args.output_root),indent=2))
