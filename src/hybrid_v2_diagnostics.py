"""Locate v2 misses by stage using historical evidence, not the new holdout."""
from pathlib import Path
import pandas as pd


def inspect(root,dest):
    p=root/'data/processed/calibration/holdout'
    labels=pd.read_csv(root/'tests/fixtures/calibration_labels/holdout_labels.csv')
    a=pd.read_csv(p/'detector_v2/availability.csv'); s=pd.read_csv(p/'detector_v2/signals.csv')
    matches=pd.read_csv(p/'event_matches.csv').query("detector == 'seasonal_conservative'")
    rows=[]
    for r in labels.itertuples():
        def segment(f):
            return f.loc[f.source.eq(r.source)&f.segment.eq(r.segment)&f.kpi_id.eq(r.kpi_id)&f.date.between(r.date,r.end_date)]
        m=matches.loc[matches.event_id.eq(r.event_id)].set_index('unit'); scope=segment(a); signal=segment(s)
        status=('ACTIONABLE' if pd.notna(m.at['actionable','matched_id']) else 'INCIDENT_ONLY' if pd.notna(m.at['incident','matched_id'])
                else 'CANDIDATE_ONLY' if pd.notna(m.at['alert','matched_id']) else 'NOT_EVALUABLE' if not m.at['alert','evaluable']
                else 'FILTERED' if len(signal) else 'NO_BAND_CROSSING')
        rows.append(dict(event_id=r.event_id,kpi=r.kpi_id,intensity=r.intensity,duration=(pd.Timestamp(r.end_date)-pd.Timestamp(r.date)).days+1,
            outcome=status,states=';'.join(sorted(set(scope.state))),methods=';'.join(sorted(set(scope.method.dropna()))),
            filter_reasons=';'.join(sorted(set(signal.filter_reason.dropna()))), observations=len(scope)))
    f=pd.DataFrame(rows); dest.parent.mkdir(parents=True,exist_ok=True); f.to_csv(dest,index=False)
    return {str(k):int(v) for k,v in f.outcome.value_counts().items()}
