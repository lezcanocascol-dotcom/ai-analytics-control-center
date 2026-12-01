"""Run independent statistical and business paths over quality-authorized KPI operands."""
import json
import numpy as np
import pandas as pd
from anomaly_consolidation import identity
from hierarchical_monitoring import build_series
from hybrid_statistical_detection import estimate
from hybrid_business_rules import corroboration,rule
from persistent_change_detection import advance
from evidence_validation import volume,validate
from incident_lifecycle import consolidate
from kpi_engine import save

FAMILY={'marketing':{'spend','conversions','cpa','cpc','platform_roas','ctr'},'digital':{'sessions'},
        'business':{'revenue'},'aligned':{'ga4_events_per_signup'}}
IMPACT_UNITS={'ctr':'click equivalents','conversions':'conversions','sessions':'sessions','ga4_events_per_signup':'key events'}


def analyze(path,meta,cfg,variant_names,split):
    channel_of={}
    for name in ('fact_marketing_daily.csv','fact_digital_analytics_daily.csv','fact_business_daily.csv'):
        pairs=pd.read_csv(path/name,usecols=['campaign','channel']).drop_duplicates()
        channel_of.update(zip(pairs.campaign,pairs.channel))
    runs={n:{k:[] for k in ('availability','signals','business_signals','candidates')} for n in variant_names}
    for family,source,level,seg,days,grid,blocked in build_series(path,meta):
        columns={f:grid[f].to_numpy(dtype=float) for f in grid}
        parsed=json.loads(seg)
        for kpi in sorted(FAMILY[family]):
            p=cfg['profiles'][kpi]; ops=p['op']; raw=columns[ops[0]]
            d=columns[ops[1]] if len(ops)==2 else np.ones(len(days))
            values=np.divide(raw,d,out=np.full_like(raw,np.nan),where=d>0)
            expected_sign=1 if p['direction']=='up' else -1
            accum=0.;streak=0
            for i,day in enumerate(days):
                core=dict(date=day,source=source,level=level,segment=seg,kpi_id=kpi)
                prior=np.arange(max(0,i-cfg['history_window']),i); prior=prior[np.isfinite(values[prior])]
                state='DATA_QUALITY_BLOCKED' if blocked[i] else 'KPI_UNAVAILABLE' if not np.isfinite(values[i]) else 'INSUFFICIENT_HISTORY' if len(prior)<cfg['minimum_history'] else 'READY'
                if state!='READY':
                    accum,streak,_=advance(None,accum,streak,cfg['cusum'])
                    for run in runs.values():run['availability'].append(dict(core,state=state,observed=None,expected=None,reason=state))
                    continue
                current=float(values[i]); past=values[prior]
                expected,sigma=estimate(p['method'],past,i-prior,p['noise'])
                signed=expected_sign*(current-expected); score=signed/sigma
                accum,streak,persistent=advance(score,accum,streak,cfg['cusum'])
                baseline=float(np.median(past[-14:])); delta=expected_sign*(current-baseline)
                relative=delta/max(abs(baseline),p['noise'])
                paired,detail=corroboration(kpi,columns,i,prior[-14:]); vol,margin=volume(kpi,columns,i,prior,cfg)
                impact=max(0.,delta)*float(d[i]); reliability=1. if vol else .55
                # Warning-day gaps were masked upstream; confidence is data quality, not probability.
                for name,run in runs.items():
                    v=cfg['variants'][name]
                    crossed=score>=v['stat']
                    business,strong=rule(kpi,delta,relative,impact,p,v,paired)
                    promotion,reason=validate(crossed,business,strong,persistent,vol,relative>=p['relative']*.55)
                    row=dict(core,observed=current,expected=expected,business_expected=baseline,method=p['method'],
                             lower_bound=expected-sigma*v['stat'],upper_bound=expected+sigma*v['stat'],state='EVALUABLE' if vol else 'LOW_VOLUME',reason=reason)
                    run['availability'].append(row)
                    if not (crossed or persistent or business):continue
                    evid=dict(row,direction=p['direction'],statistical_crossing=crossed,business_rule=business,
                        strong_business_rule=strong,persistent=persistent,persistence_days=streak,statistical_score=score,cusum=accum,
                        historical_n=len(prior),history_last=days[prior[-1]],relative_change=relative,impact_proxy=impact,
                        impact_unit=IMPACT_UNITS.get(kpi,'EUR proxy'),data_reliability=reliability,volume_margin=margin,
                        paired_evidence=detail,disposition='CANDIDATE' if promotion else 'MONITORING',
                        signal_id=identity(split,name,kpi,source,seg,day),channel=parsed.get('channel',channel_of.get(parsed.get('campaign'),'')))
                    if crossed or persistent:run['signals'].append(evid)
                    if business:run['business_signals'].append(evid)
                    if promotion:
                        policy=cfg['review']; w=policy['weights']
                        priority=sum(w[k]*x for k,x in dict(evidence=min(1,max(0.,score)/5),impact=min(1,impact/(3*p['impact'])),
                                    persistence=min(1,streak/4),reliability=reliability,volume=min(1,margin/4)).items())
                        critical=priority>=policy['critical_priority'] and impact>=p['impact']*policy['critical_impact_multiple'] and (strong or crossed)
                        severity='CRITICAL' if critical else 'HIGH' if priority>=.60 else 'MEDIUM' if priority>=.42 else 'LOW'
                        run['candidates'].append(dict(evid,candidate_id=evid['signal_id'],priority=priority,severity=severity))
    for name,r in runs.items():
        policy=dict(cfg['review'],through_date=max(x['date'] for x in r['availability']),actionable_floor=cfg['variants'][name]['priority'])
        inc,actionable=consolidate(r['candidates'],policy,split+name)
        r['incidents']=inc;r['actionable']=actionable;r['critical']=[i for i in inc if i['severity']=='CRITICAL']
        if not {i['incident_id'] for i in r['critical']} <= {i['incident_id'] for i in actionable}:
            raise ValueError('Critical incident hidden')
    return runs


def record(run,folder):
    for name,rows in run.items():
        defaults={'availability':['date','source','segment','kpi_id','state'],'candidates':['date','candidate_id','incident_id','source','segment','kpi_id','direction']}
        frame=pd.DataFrame(rows) if rows else pd.DataFrame(columns=defaults.get(name,['incident_id','date','severity'] if name in ('incidents','actionable','critical') else ['signal_id','date','source','segment','kpi_id']))
        save(frame,folder/f'{name}.csv')
