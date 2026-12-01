"""Reconcile detector_v1 alert load against its retained evidence and operands."""
import json
from pathlib import Path
import pandas as pd
from kpi_engine import ROOT


def diagnostics(root=ROOT):
    out=root/'data/processed/calibration/diagnostics'; out.mkdir(parents=True,exist_ok=True)
    base=root/'data/processed/anomalies/baseline'
    alerts=pd.read_csv(base/'anomaly_alerts.csv'); evidence=pd.read_csv(base/'anomaly_evidence.csv')
    joined=evidence.merge(alerts[['alert_id','kpi_id','source','segment','date']],on='alert_id',validate='many_to_one')
    alerts['grain']=alerts.segment.map(lambda s:'+ '.join(json.loads(s)) or 'aggregate')
    groups=['kpi_id','source','segment','anomaly_type']
    dates=pd.to_datetime(alerts.date)
    alerts['consecutive']=alerts.assign(day=dates).sort_values(groups+['day']).groupby(groups).day.diff().dt.days.eq(1)
    for key in ['kpi_id','source','segment','grain','date','severity']:
        alerts.groupby(key).size().sort_values(ascending=False).rename('alerts').to_csv(out/f'by_{key}.csv')
    joined.groupby(['method','family']).size().sort_values(ascending=False).rename('evidence_rows').to_csv(out/'by_method.csv')
    joined.groupby(['kpi_id','source','segment','method']).size().sort_values(ascending=False).rename('evidence_rows').to_csv(out/'by_kpi_segment_method.csv')
    basek=root/'data/processed/kpis/baseline'; ad=pd.read_csv(basek/'fact_marketing_daily.csv')
    group_fields=['date','source','campaign','country','device']; ops=['impressions','clicks','conversions','spend']
    ad_index=ad.groupby(group_fields)[ops].sum()
    operands={'ctr':'impressions','cpc':'clicks','cpa':'conversions','platform_roas':'spend','ad_conversion_rate':'clicks'}
    volumes=[]
    for r in alerts.itertuples():
        seg=json.loads(r.segment)
        operand=operands.get(r.kpi_id)
        if operand and {'campaign','country','device'}<=seg.keys():
            key=tuple([r.date,r.source]+[seg[k] for k in group_fields[2:]])
            if key in ad_index.index:
                volumes.append((r.alert_id,r.kpi_id,operand,float(ad_index.loc[key,operand])))
    volume=pd.DataFrame(volumes,columns=['alert_id','kpi_id','operand','denominator'])
    volume.to_csv(out/'advertising_alert_denominators.csv',index=False)
    volume.groupby(['kpi_id','operand']).denominator.describe().to_csv(out/'advertising_denominator_distribution.csv')
    joined['absolute_score']=joined.score.abs()
    joined.groupby('method').absolute_score.describe().to_csv(out/'statistical_score_by_method.csv')
    alerts.groupby('kpi_id')[['business_impact','absolute_change','percentage_change']].describe().to_csv(out/'impact_distribution.csv')
    case_summary=[]
    old_eval=json.loads((root/'logs/anomaly_evaluation_results.json').read_text())
    for c in old_eval['cases']:
        if c['anomaly_id'] not in ('AN05','AN06'): continue
        d=pd.read_csv(root/'data/processed/anomalies/evaluation/fixtures'/f"{c['source']}.csv")
        segment=json.loads(c['segment']); segment['campaign_id']=segment.pop('campaign')
        mask=d.date.eq(c['date'])
        for k,v in segment.items():mask &= d[k].eq(v)
        case_summary.append(dict(case=c['anomaly_id'],segment=segment,conversions=float(d.loc[mask,'conversions'].sum()),
                                 spend=float(d.loc[mask,'spend'].sum())))
    checks=dict(alerts=len(alerts),distinct_alert_keys=int(alerts.alert_id.nunique()),incidents=int(alerts.incident_id.nunique()),
        native_alerts=int(alerts.grain.ne('aggregate').sum()),consecutive_same_stream=int(alerts.consecutive.sum()),
        alert_rows_with_multiple_evidence=int(joined.groupby('alert_id').size().gt(1).sum()),evidence_rows=len(joined),
        historical_end_not_prior=int(joined['last'].ge(joined.date).sum()),old_volume_cases=case_summary,
        most_common_kpis={k:int(v) for k,v in alerts.kpi_id.value_counts().head(8).items()},
        most_common_methods={k:int(v) for k,v in joined.method.value_counts().head(8).items()})
    (out/'v1_diagnostics.json').write_text(json.dumps(checks,indent=2)+'\n')
    return checks


if __name__=='__main__':
    print(json.dumps(diagnostics(),indent=2))
