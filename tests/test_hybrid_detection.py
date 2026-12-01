"""Independent checks of hybrid evidence, lifecycle, authorization, and freeze."""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import hybrid_anomaly_detector as detector
from anomaly_evaluation import verify_freeze as verify_v1
from evidence_validation import validate
from holdout_evaluation import verify
from hybrid_statistical_detection import estimate
from incident_lifecycle import consolidate
from kpi_engine import ROOT,hash_file
from persistent_change_detection import advance

CFG=json.loads((ROOT/'config/anomaly_detection_config_v3.json').read_text())


def test_business_can_promote_without_statistical_crossing():
    assert validate(False,True,True,False,True,True)[0]
    assert not validate(True,False,False,False,True,True)[0]
    assert not validate(True,True,True,True,False,True)[0]
    assert validate(False,False,False,True,True,True)[0]


def test_persistent_change_ignores_single_spike_and_resets_at_gap():
    c=CFG['cusum']; value,run,hit=advance(12,0,0,c)
    assert not hit
    assert advance(None,value,run,c)==(0.,0,False)
    value=run=0
    for _ in range(3):value,run,hit=advance(2.4,value,run,c)
    assert hit


def test_prior_trend_and_seasonality():
    past=np.arange(1,29,dtype=float); y=100-2*past
    expected,spread=estimate('trend_mad',y,past,.5)
    assert expected==100 and spread==.5
    assert estimate('seasonal_mad',y,past,.5)[0]==65


def row(i,source,seg,kpi,level,day,severity='HIGH'):
    return dict(candidate_id=str(i),source=source,segment=seg,kpi_id=kpi,level=level,date=day,severity=severity,
        direction='down',relative_change=.4,priority=.9,impact_proxy=50,impact_unit='EUR',channel='Paid Search')


def test_hierarchy_links_without_impact_duplication():
    rows=[row(1,'ads','{}','spend','source','2027-01-01'),row(2,'ads','{"campaign":"c"}','spend','campaign','2027-01-01'),
          row(3,'ads','{"campaign":"c"}','spend','campaign','2027-01-02','CRITICAL'),
          row(4,'ads','{"campaign":"c"}','cpa','campaign','2027-01-02')]
    policy=dict(CFG['review'],through_date='2027-01-02',actionable_floor=.4)
    incidents,queue=consolidate(rows,policy,'test')
    child=next(x for x in incidents if x['parent_incident_id'])
    assert child['duration_days']==2 and child['cumulative_impact']==100 and child['attributable_impact'] is None
    assert child['status']=='OPEN' and child['incident_id'] in {i['incident_id'] for i in queue}
    assert len(incidents)==3 and sum(i['candidate_count'] for i in incidents)==4


def test_critical_queue_has_no_hard_cap():
    rows=[row(i,'ads',json.dumps({'campaign':str(i)}),'spend','campaign','2027-01-01','CRITICAL') for i in range(12)]
    p=dict(CFG['review'],through_date='2027-01-01',actionable_floor=.4)
    assert len(consolidate(rows,p,'test')[1])==12


def test_signal_preservation_replay_and_future_invariance(tmp_path,monkeypatch):
    for name in ('fact_marketing_daily.csv','fact_digital_analytics_daily.csv','fact_business_daily.csv'):
        (tmp_path/name).write_text('campaign,channel\n')
    days=pd.date_range('2027-01-01',periods=22).strftime('%Y-%m-%d').tolist()
    v=np.full(22,1000.);v[18]=620;v[21]=200
    def run(x):
        monkeypatch.setattr(detector,'build_series',lambda path,meta: iter([('business','crm_subscriptions','global','{}',days,
            pd.DataFrame({'revenue':x,'new_subscriptions':10}),np.zeros(22,bool))]))
        return detector.analyze(tmp_path,{},CFG,['sensitive'],'fixture')['sensitive']
    a=run(v); assert a==run(v)
    assert a['signals'] and a['business_signals'] and a['candidates']
    for signal in a['signals']:assert signal['history_last']<signal['date']
    changed=v.copy();changed[21]=10_000
    b=run(changed); assert [x for x in a['availability'] if x['date']<days[-1]]==[x for x in b['availability'] if x['date']<days[-1]]


def test_audit_and_quality_gates():
    root=ROOT/'data/processed/hybrid'; report=json.loads((ROOT/'logs/hybrid_detection_run.json').read_text())
    freeze=ROOT/'logs/detector_v3_frozen.json'; assert verify(ROOT,freeze)['selected']==CFG['selected']
    assert hash_file(freeze)==report['freeze_sha256']; verify_v1(ROOT); verify(ROOT,ROOT/'logs/detector_v2_frozen.json')
    seeds=set(); calendars=[];hashes=set()
    for s in ('development','calibration','holdout'):
        info=json.loads((root/s/'run.json').read_text()); seeds.add(info['seed']);hashes.add(info['label_sha256'])
        calendars.append(set(pd.read_csv(root/s/'inputs/reference/dim_date.csv').date))
        assert info['label_sha256']==hash_file(ROOT/f'tests/fixtures/hybrid_labels/{s}.csv')
        assert set(info['gates'].values())=={'PASSED'}
    assert len(seeds)==len(hashes)==3 and all(not a&b for i,a in enumerate(calendars) for b in calendars[i+1:])
    avail=pd.read_csv(root/'production_shadow/detector_v3/availability.csv')
    held=['ga4_daily','google_ads_daily','ga4_daily+crm_subscriptions','google_ads_daily+meta_ads_daily']
    assert avail.loc[avail.source.isin(held),'state'].eq('DATA_QUALITY_BLOCKED').all()
    queue=pd.read_csv(root/'holdout/detector_v3/actionable.csv'); crit=pd.read_csv(root/'holdout/detector_v3/critical.csv')
    assert set(crit.incident_id)<=set(queue.incident_id)
