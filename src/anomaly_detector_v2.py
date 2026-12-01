"""A selective, audit-first portfolio of causal-in-time KPI baselines."""
from collections import defaultdict
from datetime import date
import json
from pathlib import Path
import numpy as np
import pandas as pd

from anomaly_consolidation import identity
from kpi_availability import authorize
from materiality_filter import exposure, materialize
from incident_prioritization import consolidate, priority, queue


def fitted(history,today,settings):
    """Return alternatives using only past valid (calendar offset, value) pairs."""
    idx,x=history
    if len(x)<settings['minimum']:
        return {}
    median=np.median(x)
    weekday=x[(today-idx)%7==0]
    season=np.median(weekday) if len(weekday)>=settings['weekday_minimum'] else median
    # Robust lag-7 slope avoids fitting a weekly cycle as growth.
    pairs={i:v for i,v in zip(idx,x)}
    slopes=[(v-pairs[i-7])/7 for i,v in pairs.items() if i-7 in pairs]
    slope=float(np.median(slopes)) if slopes else 0
    detrended=x+slope*(today-idx)
    cloud=detrended[(today-idx)%7==0]
    trend=np.median(cloud) if len(cloud)>=settings['weekday_minimum'] else np.median(detrended)
    mean=float(np.average(x,weights=2**((idx-today)/settings['ewma_half_life_days'])))
    mad=lambda v: float(1.4826*np.median(np.abs(v-np.median(v))))
    quantile=float(np.quantile(np.abs(x-median),settings['percentile_quantile']))
    return dict(rolling_median=(median,mad(x)),seasonal_mad=(season,mad(x)),trend_mad=(trend,mad(detrended)),
                ewma=(mean,mad(x)),percentile=(median,quantile))


def read_series(path,meta,config):
    root=Path(path)
    gate={i['source']:i for i in meta['quality_sources']}
    dates=sorted(pd.read_csv(root/'fact_kpi_daily.csv',usecols=['period_end']).period_end.unique())
    gaps=meta['coverage_gaps']
    domains={'marketing':('fact_marketing_daily.csv',['campaign','country','device'],['google_ads_daily','meta_ads_daily']),
             'business':('fact_business_daily.csv',['country'],['crm_subscriptions']),
             'digital':('fact_digital_analytics_daily.csv',['campaign','country','device'],['ga4_daily'])}
    for group,(filename,keys,sources) in domains.items():
        raw=pd.read_csv(root/filename)
        if len(raw) and (not raw.run_id.eq(meta['run_id']).all() or not raw.quality_run_id.eq(meta['quality_run_id']).all()
                         or not raw.scenario.eq(meta['scenario']).all()):
            raise ValueError(f'KPI/gate provenance mismatch: {filename}')
        subset={k:p for k,p in config['profiles'].items() if p['source_group']==group}
        cols=sorted(set(f for p in subset.values() for f in p['operands']+p['volume']))
        for source in sources:
            if not authorize(gate.get(source,{})):
                for k,p in subset.items():
                    for d in dates:yield k,source,'{}',d,None,None,'DATA_QUALITY_BLOCKED'
                continue
            part=raw.loc[raw.source.eq(source)]
            if part.empty:
                for k,p in subset.items():
                    for d in dates:yield k,source,'{}',d,None,None,'KPI_UNAVAILABLE'
                continue
            fact=part.groupby([*keys,'date'],as_index=False)[cols].sum(min_count=1)
            for seg,part in fact.groupby(keys):
                if not isinstance(seg,tuple):seg=(seg,)
                segment=json.dumps(dict(zip(keys,seg)),sort_keys=True)
                grid=part.set_index('date').reindex(dates)
                known=grid.index.isin(gaps.get(source,[]))
                arr={f:grid[f].to_numpy(dtype=float) for f in cols}
                for k,p in subset.items():
                    inputs=p['operands']
                    x=arr[inputs[0]].copy()
                    if len(inputs)==2:
                        y=arr[inputs[1]]; x=np.divide(x,y,out=np.full_like(x,np.nan),where=y>0)
                    x[known]=np.nan
                    for i,d in enumerate(dates):
                        if not np.isfinite(x[i]):
                            yield k,source,segment,d,None,None,'DATA_QUALITY_BLOCKED' if known[i] else 'KPI_UNAVAILABLE'; continue
                        beg=max(0,i-config['history']['window']); inds=np.arange(beg,i); obs=x[beg:i]; good=np.isfinite(obs)
                        prior_idx=inds[good]
                        baselines=fitted((prior_idx,obs[good]),i,config['history'])
                        current={f:float(arr[f][i]) for f in cols}
                        past={f:arr[f][prior_idx] for f in cols}
                        yield k,source,segment,d,(float(x[i]),current,past,baselines,len(prior_idx)),p,'READY' if baselines else 'INSUFFICIENT_HISTORY'


def run_candidates(kpi_path,meta,config,names,split):
    streams={n:dict(availability=[],signals=[],candidates=[]) for n in names}
    for kpi,source,seg,d,data,profile,state in read_series(kpi_path,meta,config):
        for name,run in streams.items():
            trial=config['candidates'][name]
            row=dict(date=d,source=source,segment=seg,kpi_id=kpi,state=state,reason='',observed=None,expected=None)
            if state=='READY':
                x,current,past,alternatives,sample_n=data
                method=profile['preferred'] if trial['methods']=='preferred' else trial['methods']
                expected,spread=alternatives[method]
                denominator=max(spread,profile['noise_floor'])
                score=(x-expected)/denominator
                cutoff=trial['percentile_multiplier'] if method=='percentile' else trial['score_limit']
                volume_ok,why,volume=exposure(current,past,profile,config['minimum_volume'],trial['floor_scale'])
                material,relative,impact=materialize(kpi,x,expected,current,past,profile,trial['materiality_scale'])
                crossed=(score>=cutoff if profile['direction']=='up' else score<=-cutoff)
                row.update(observed=x,expected=expected,lower_bound=expected-cutoff*denominator,upper_bound=expected+cutoff*denominator,method=method)
                row['state']='EVALUABLE' if volume_ok else 'LOW_VOLUME'; row['reason']=why
                if crossed:
                    signal=dict(row,direction=profile['direction'],score=score,relative_change=relative,impact_proxy=impact,
                        volume_ratio=volume,sample_n=sample_n,cutoff=cutoff,signal_id=identity(split,name,kpi,source,seg,d),
                        disposition='CANDIDATE' if volume_ok and material else 'FILTERED',filter_reason=why if not volume_ok else '' if material else 'below materiality floors')
                    run['signals'].append(signal)
                    if volume_ok and material:
                        run['candidates'].append(dict(signal,candidate_id=signal['signal_id']))
            run['availability'].append(row)
    for name,r in streams.items():
        history=defaultdict(list); settings=config['priority']
        for row in sorted(r['candidates'],key=lambda x:x['date']):
            k=(row['source'],row['segment'],row['kpi_id'],row['direction']); prior=history[k]
            recent=sum((date.fromisoformat(row['date'])-date.fromisoformat(day)).days<=settings['episode_gap_days'] for day in prior)
            p=config['profiles'][row['kpi_id']]
            rank=priority(row['relative_change'],row['impact_proxy'],p,row['volume_ratio'],row['score'],recent,settings)
            row['priority']=rank
            row['severity']='CRITICAL' if rank>=settings['critical_floor'] and row['impact_proxy']>=p['impact_floor']*settings['critical_impact_multiple'] else 'HIGH' if rank>=settings['high_floor'] else 'MEDIUM' if rank>=settings['medium_floor'] else 'LOW'
            prior.append(row['date'])
        r['incidents']=consolidate(r['candidates'],settings,name)
        r['actionable']=queue(r['incidents'],settings)
    return streams
