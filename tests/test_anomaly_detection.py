"""Manual statistical examples independent of the final performance fixtures."""
from datetime import date,timedelta
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from anomaly_consolidation import attach_ids, incidents
from anomaly_detection_engine import ROOT, scan, data_state
from anomaly_evaluation import performance
from anomaly_scoring import prioritize
from seasonal_baseline import history
from statistical_detectors import band, directional


def config():
    return json.loads((ROOT/'config/anomaly_detection_config.json').read_text())


@pytest.mark.parametrize('name,x,expected',[
    ('z_score',[1,2,3],2),('modified_z',[1,2,3],2),('iqr',[1,2,3,4],2.5),
    ('rolling_mean',[1,2,6],3),('rolling_median',[1,2,6],2),('percentage_change',[1,2,6],6),
    ('rolling_std',[1,2,6],2),('percentile',[1,2,6],2),('same_weekday',[1,2,6],2)])
def test_detector_methods(name,x,expected):
    base,low,high,_=band(name,30,np.array(x),config()['methods'][name])
    assert base==expected and low<=base<=high


def test_outliers_and_zero_dispersion():
    profile={'min_absolute':3,'min_relative':.35,'direction':'both'}
    assert directional(1,10,5,15,profile)=='down'
    assert directional(19,10,5,15,profile)=='up'
    assert directional(11,10,5,15,profile) is None
    for method in ('z_score','modified_z','iqr','rolling_std'):
        assert band(method,10,np.array([2,2,2]),config()['methods'][method]) is None


def test_windows_skip_current_future_and_match_weekday():
    days=[date(2025,1,1)+timedelta(days=i) for i in range(35)]
    values=np.arange(35,dtype=float)
    first=history(days,28,values,28,4,weekday=True)
    np.testing.assert_array_equal(first[0],[0,7,14,21]); assert first[2]==days[21].isoformat()
    values[28:]=999
    np.testing.assert_array_equal(first[0],history(days,28,values,28,4,True)[0])
    np.testing.assert_array_equal(history(days,28,values,7,4)[0],np.arange(21,28))
    assert history(days,3,values,7,6) is None


def test_blocked_unavailable_and_small_denominator():
    dates=pd.date_range('2025-01-01',periods=35).strftime('%Y-%m-%d')
    data=pd.DataFrame(dict(date=dates,value=[.05]*34+[.001],volume=[300]*34+[1],status='AVAILABLE',reason=''))
    states,alerts,_=scan('ctr','a','a','{}',data,[],config(),'test','run')
    assert states[-1]['status']=='NOT_APPLICABLE' and not alerts
    assert any(r['status']=='INSUFFICIENT_HISTORY' for r in states)
    assert data_state('INCOMPLETE_PERIOD','gap')=='DATA_QUALITY_BLOCKED'
    assert data_state('UNAVAILABLE','source: FAILED')=='DATA_QUALITY_BLOCKED'
    assert data_state('ZERO_DENOMINATOR','observed zero')=='KPI_UNAVAILABLE'


def test_multimethod_consolidation_and_reproducibility():
    ds=pd.date_range('2025-01-01',periods=35).strftime('%Y-%m-%d')
    vals=[100+i%7 for i in range(34)]+[500]
    frame=pd.DataFrame(dict(date=ds,value=vals,volume=vals,status='AVAILABLE',reason=''))
    a=scan('spend','ads','ads','{}',frame,[],config(),'test','run')
    assert a==scan('spend','ads','ads','{}',frame,[],config(),'test','run')
    assert len(a[1])==1 and len(a[2])>=2
    assert all(e['last']<a[1][0]['date'] for e in a[2])
    assert len(incidents(a[1]))==1
    other=attach_ids(dict(a[1][0],kpi_id='cpa'),config()['consolidation'])
    assert other['incident_id']==a[1][0]['incident_id'] and other['alert_id']!=a[1][0]['alert_id']


def test_severity_and_precision_are_separate():
    weight=config()['severity']
    low=prioritize(.02,1,100,1,.1,[{'family':'statistical'}],weight)
    high=prioritize(3,800,100,3,2,[{'family':'statistical'}],weight)
    assert low[1]=='LOW' and high[1]=='CRITICAL' and low[2]==high[2]=='LIMITED'
    assert performance(2,1,2)['recall']==.5
    assert performance(2,1,2)['precision']==pytest.approx(2/3)
    assert performance(0,0,0)['f1'] is None


def test_evaluation_segment_aliases():
    from anomaly_evaluation import native_segment
    assert native_segment({'campaign_id':'c','country':'ES'},'google_ads_daily',{})=={'campaign':'c','country':'ES'}
    assert native_segment({'campaign':'name'},'ga4_daily',{'name':'c'})=={'campaign':'c'}


def test_delivered_scenarios_are_separate_and_replayed():
    from anomaly_evaluation import verify_freeze
    from kpi_engine import hash_file
    record=json.loads((ROOT/'logs/anomaly_detection_run.json').read_text())
    assert [r['scenario'] for r in record['scenarios']]==['production','baseline','evaluation']
    assert len({r['run_id'] for r in record['scenarios']})==3
    assert verify_freeze(ROOT)==record['evaluation']['freeze_sha256']
    for line in (ROOT/'logs/anomaly_outputs_replay.sha256').read_text().splitlines():
        expected,path=line.split(maxsplit=1)
        assert hash_file(ROOT/path)==expected
    for run in record['scenarios'][:2]:
        for name,val in run['input_hashes'].items():
            path={'daily':'fact_kpi_daily.csv','marketing':'fact_marketing_daily.csv','digital':'fact_digital_analytics_daily.csv','business':'fact_business_daily.csv'}[name]
            assert hash_file(ROOT/'data/processed/kpis'/run['scenario']/path)==val
    prod=pd.read_csv(ROOT/'data/processed/anomalies/production/anomaly_alerts.csv')
    assert not prod.source.str.contains('ga4_daily|google_ads_daily').any()
    assert set(record['evaluation']['fixture_gate'].values())=={'PASSED'}
