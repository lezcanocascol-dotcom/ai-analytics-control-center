"""Compare alert, episode and review burden on a common authorized input."""
import json
from datetime import date
import pandas as pd
from anomaly_evaluation import performance


def assess(labels,avail,alerts,incidents,actionable,delay):
    label_rows=labels.to_dict('records')
    a=avail.copy(); b=alerts.copy()
    blocked_states={'NORMAL','ANOMALY','EVALUABLE'}
    matches=[]
    injection_days={d for r in label_rows for d in pd.date_range(r['date'],r['end_date']).strftime('%Y-%m-%d')}
    specs=[('alert','candidate_id',set(b.candidate_id),b[['candidate_id','date']]),
           ('incident','incident_id',set(incidents.incident_id),incidents[['incident_id','date']]),
           ('actionable','incident_id',set(actionable.incident_id),actionable[['incident_id','date']])]
    result=[]
    for unit,id_field,valid,table in specs:
        used=set(); evaluable=0; found=0; days=[]
        for r in label_rows:
            cutoff=min(date.fromisoformat(r['end_date']),date.fromisoformat(r['date'])+pd.Timedelta(days=delay))
            same=lambda f:(f.kpi_id.eq(r['kpi_id'])&f.source.eq(r['source'])&f.segment.eq(r['segment'])&
                            f.date.between(r['date'],cutoff.isoformat()))
            relevant=a.loc[same(a)]
            ready=bool(r['observed_effect'] and relevant.state.isin(blocked_states).any())
            hits=b.loc[same(b)&b.direction.eq(r['direction'])&b[id_field].isin(valid-used)].sort_values(['date',id_field])
            hit=hits.iloc[0] if ready and len(hits) else None
            evaluable+=ready; found+=hit is not None
            if hit is not None:
                used.add(hit[id_field]); days.append((date.fromisoformat(hit.date)-date.fromisoformat(r['date'])).days)
            matches.append(dict(event_id=r['event_id'],kpi_id=r['kpi_id'],intensity=r['intensity'],unit=unit,evaluable=ready,
                  matched_id=hit[id_field] if hit is not None else '',delay_days=days[-1] if hit is not None else None,
                  reason='matched' if hit is not None else 'no matching detection' if ready else
                    'injection did not change KPI in intended direction' if not r['observed_effect'] else ';'.join(sorted(set(relevant.state))) or 'not monitored'))
        m=performance(found,len(valid-used),evaluable-found)
        n=len(label_rows)
        m.update(unit=unit,expected=n,evaluable=evaluable,coverage=evaluable/n if n else None,volume=len(valid),
                 mean_delay_days=sum(days)/len(days) if days else None,no_injection_day_volume=int((~table.date.isin(injection_days)).sum()))
        result.append(m)
    return result,matches


def tables_v2(run):
    frame=lambda key,cols:pd.DataFrame(run[key]) if run[key] else pd.DataFrame(columns=cols)
    return (frame('availability',['kpi_id','source','segment','date','state']),
            frame('candidates',['kpi_id','source','segment','date','direction','candidate_id','incident_id']),
            frame('incidents',['incident_id','date','severity']),frame('actionable',['incident_id','date','severity']))


def tables_v1(folder):
    a=pd.read_csv(folder/'detection_availability.csv').rename(columns={'status':'state'})
    b=pd.read_csv(folder/'anomaly_alerts.csv').rename(columns={'alert_id':'candidate_id','anomaly_type':'direction'})
    e=pd.read_csv(folder/'anomaly_incidents.csv')
    return a,b,e,e.copy()


def shared_alert_metrics(labels,tables,delay):
    cohort=labels.loc[labels.kpi_id.ne('cpc')]
    allowed=set(cohort.kpi_id)
    a,b,e,q=tables
    native=b.segment.map(lambda s:json.loads(s))
    part=b.loc[b.kpi_id.isin(allowed)&native.map(bool)]
    keys=set(part.incident_id)
    scoped=(a.loc[a.kpi_id.isin(allowed)],part,e.loc[e.incident_id.isin(keys)],q.loc[q.incident_id.isin(keys)])
    return assess(cohort,*scoped,delay)[0][0]


def evaluate_versions(labels,versions,delay):
    rows=[]; matches=[]
    for version,tables in versions.items():
        summary,details=assess(labels,*tables,delay)
        summary.append(dict(shared_alert_metrics(labels,tables,delay),unit='alert_shared_native'))
        rows.extend(dict(detector=version,**r) for r in summary)
        matches.extend(dict(detector=version,**r) for r in details)
    return pd.DataFrame(rows),pd.DataFrame(matches)
