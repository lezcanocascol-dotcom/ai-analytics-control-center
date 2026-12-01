"""Independent numerical tests and evidence checks for the frozen experiment."""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from anomaly_detector_v2 import fitted, read_series
from anomaly_evaluation import verify_freeze as verify_v1
from detector_comparison import assess
from holdout_evaluation import guard_split, verify
from incident_prioritization import consolidate, queue
from kpi_engine import ROOT, hash_file
from materiality_filter import exposure, materialize


CFG=json.loads((ROOT/'config/anomaly_detection_config_v2.json').read_text())


def test_materiality_requires_absolute_relative_and_impact():
    p=CFG['profiles']['cpa']; past={}
    assert materialize('cpa',4,1,{'conversions':1},past,p,1)[0] is False
    assert materialize('cpa',4,1,{'conversions':10},past,p,1)[0] is True
    assert materialize('cpa',.1,4,{'conversions':100},past,p,1)[0] is False


def test_ratio_uses_observed_volume_but_count_drop_can_use_history():
    p=CFG['profiles']['cpa']; now={'conversions':1,'clicks':40,'spend':60}
    hist={k:np.array([8,10,12]) for k in now}
    assert exposure(now,hist,p,CFG['minimum_volume'],1)[0] is False
    assert exposure(now,hist,CFG['profiles']['conversions'],CFG['minimum_volume'],1)[0] is True


def test_seasonal_baselines_and_no_future_values():
    past=np.arange(28); y=100+2*past+(past%7==0)*40
    stats=fitted((past,y),28,CFG['history'])
    assert stats['trend_mad'][0]==196
    assert stats['seasonal_mad'][0]!=stats['rolling_median'][0]
    y2=np.r_[y,900,1000]
    np.testing.assert_equal(stats,fitted((past,y2[:28]),28,CFG['history']))
    assert fitted((past[:10],y[:10]),28,CFG['history'])=={}


def test_episode_merges_related_kpis_but_keeps_all_candidates():
    rows=[dict(source='a',segment='{}',date=d,candidate_id=str(i),kpi_id=k,priority=.5,severity='MEDIUM')
          for i,(d,k) in enumerate([('2026-01-01','spend'),('2026-01-02','cpa'),('2026-01-04','cpa')])]
    inc=consolidate(rows,CFG['priority'],'v2')
    assert len(inc)==2 and len(rows)==3 and rows[0]['incident_id']==rows[1]['incident_id']!=rows[2]['incident_id']
    assert sum(i['candidate_count'] for i in inc)==3


def test_critical_above_review_budget_is_never_hidden():
    items=[dict(incident_id=str(i),date='2026-01-01',severity='CRITICAL',priority=.9) for i in range(13)]
    items.append(dict(incident_id='optional',date='2026-01-01',severity='HIGH',priority=.7))
    retained=queue(items,CFG['priority'])
    assert {i['incident_id'] for i in retained}=={str(i) for i in range(13)}


def test_exact_matching_and_protocol_metrics():
    m=dict(date='2026-01-01',source='a',segment='{}',kpi_id='cpa')
    labels=pd.DataFrame([dict(**m,end_date=m['date'],event_id='e',direction='up',intensity='HIGH',observed_effect=True)])
    a=pd.DataFrame([dict(**m,state='EVALUABLE')])
    b=pd.DataFrame([dict(**m,candidate_id='1',incident_id='x',direction='up'),dict(**m,candidate_id='2',incident_id='x',direction='down')])
    e=pd.DataFrame([dict(incident_id='x',date=m['date'])]); q=e.copy()
    results,_=assess(labels,a,b,e,q,1)
    assert results[0]['precision']==.5 and results[0]['recall']==1
    assert results[1]['precision']==1 and results[1]['coverage']==1


def test_holdout_requires_freeze(tmp_path):
    with pytest.raises(ValueError,match='before configuration freeze'):
        guard_split(tmp_path,'holdout',tmp_path/'missing')
    guard_split(tmp_path,'development')


def test_gate_and_scope_preservation_on_delivered_run():
    f=ROOT/'data/processed/calibration/production_shadow/detector_v2'
    a=pd.read_csv(f/'availability.csv'); b=pd.read_csv(f/'candidates.csv')
    blocked=['ga4_daily','google_ads_daily']
    assert a.loc[a.source.isin(blocked),'state'].eq('DATA_QUALITY_BLOCKED').all()
    assert not b.source.isin(blocked).any()
    assert len(a.loc[a.state.eq('DATA_QUALITY_BLOCKED')])>0


def test_frozen_hashes_distinct_inputs_and_output_evidence():
    v1=verify_v1(ROOT)
    freeze=ROOT/'logs/detector_v2_frozen.json'; record=verify(ROOT,freeze)
    result=json.loads((ROOT/'logs/anomaly_calibration_run.json').read_text())
    assert result['holdout_freeze_sha256']==hash_file(freeze)
    assert record['selected']==CFG['selected_candidate']
    assert v1==json.loads((ROOT/'logs/anomaly_evaluation_results.json').read_text())['freeze_sha256']
    seeds=set(); label_hashes=set(); calendars=[]
    for split in ('development','calibration','holdout'):
        folder=ROOT/'data/processed/calibration'/split
        meta=json.loads((folder/'experiment_run.json').read_text())
        seeds.add(meta['seed']); label_hashes.add(meta['label_sha256'])
        assert hash_file(ROOT/f'tests/fixtures/calibration_labels/{split}_labels.csv')==meta['label_sha256']
        assert all(hash_file(folder/'inputs/clean'/f'{name}.csv')==digest for name,digest in meta['input_hashes'].items())
        calendars.append(set(pd.read_csv(folder/'inputs/reference/dim_date.csv').date))
        assert set(meta['quality_gate'].values())=={'PASSED'}
    assert len(seeds)==len(label_hashes)==3
    assert all(not a&b for i,a in enumerate(calendars) for b in calendars[i+1:])
