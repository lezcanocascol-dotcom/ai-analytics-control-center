"""Independent KPI arithmetic, time and gate fixtures plus delivered run checks."""
import json
from pathlib import Path
import sys

import pandas as pd
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from business_kpis import Ledger
from kpi_availability import authorize, blockers, compute
from kpi_engine import ROOT, build_scenario, hash_file, sum_quality_window
from kpi_reconciliation import compare, paid_join, safe_join
from time_intelligence import change, comparisons, periods


@pytest.mark.parametrize('num,den,expected',[(20,100,.2),(45,20,2.25),(45,5,9),(135,45,3)])
def test_ctr_cpc_cpa_roas(num,den,expected):
    assert compute(num,den,has_denominator=True)==(expected,'AVAILABLE','')


def test_ratio_uses_sums_not_mean_of_percentages():
    df=pd.DataFrame({'clicks':[1,45],'impressions':[10,90]})
    n,d=(sum_quality_window(df,f,0,1) for f in df.columns)
    assert compute(n,d,has_denominator=True)[0]==.46
    assert (df.clicks/df.impressions).mean()==.3


def test_zero_null_blocked_and_not_applicable_are_distinct():
    assert compute(0)[0:2]==(0,'AVAILABLE')
    assert compute(1,0,has_denominator=True)[0:2]==(None,'ZERO_DENOMINATOR')
    assert compute(None)[0:2]==(None,'NULL_INPUT')
    assert compute(None,applicable=False)[1]=='NOT_APPLICABLE'
    assert compute(5,blocked='FAILED')[0:2]==(None,'UNAVAILABLE')
    assert compute(5,complete=False)[1]=='INCOMPLETE_PERIOD'
    assert sum_quality_window(pd.DataFrame({'a':[1,None]}),'a',0,1) is None


def test_gate_is_fail_closed():
    gate={'x':{'gate':'FAILED','kpi_eligible':True},'y':{'gate':'PASSED_WITH_WARNINGS','kpi_eligible':True},
          'z':{'gate':'PASSED','kpi_eligible':False}}
    assert not authorize(gate['x']) and authorize(gate['y']) and not authorize(gate['z'])
    assert 'MISSING' in blockers(['missing'],gate)
    assert blockers(['x','y'],gate).startswith('x: FAILED')


def test_join_rejects_duplicate_and_unknown_reference():
    f=pd.DataFrame({'id':['a','a'],'m':[3,4]})
    dim=pd.DataFrame({'id':['a'],'label':['Paid']})
    got=safe_join(f,dim,'id',['label'])
    assert compare('test','a','join',{'m':7},{'m':got.m.sum()})[0]['passed']
    with pytest.raises(pd.errors.MergeError):
        safe_join(f,pd.concat([dim,dim]),'id',['label'])
    with pytest.raises(ValueError,match='Unmatched'):
        safe_join(f,dim.assign(id='b'),'id',['label'])
    with pytest.raises(ValueError,match='Totals differ'):
        compare('test','a','join',{'m':7},{'m':8})


def test_paid_join_does_not_invent_missing_spend():
    keys=dict(date=['2024-01-01'],channel=['Paid'],campaign=['x'],country=['ES'])
    a=pd.DataFrame(dict(**keys,paid_spend=[10])); b=pd.DataFrame(dict(**keys,paid_new_customers=[2]))
    assert paid_join(a,b).iloc[0].paid_new_customers==2
    assert paid_join(a,b.iloc[:0]).iloc[0].paid_new_customers==0
    assert pd.isna(paid_join(a.iloc[:0],b).iloc[0].paid_spend)


def test_ledger_opening_cohort_and_mrr():
    ds=['2024-01-01','2024-01-02','2024-01-03']
    cols='date acquisition_date subscription_plan revenue new_customers new_subscriptions renewals cancellations'.split()
    ledger=Ledger(pd.DataFrame([(ds[0],ds[0],'a',10,1,1,0,0),(ds[1],ds[1],'a',10,1,1,0,0),
                                (ds[2],ds[0],'a',0,0,0,0,1)],columns=cols),ds,{'a':10})
    assert ledger.window(1,2)==dict(revenue=10,new_customers=1,new_subscriptions=1,renewals=0,cancellations=1,
                                    closing_active=1,closing_mrr=10,opening_active=1,active_during_period=2,opening_cohort_cancellations=1)
    assert ledger.window(0,0)['closing_active']==1
    assert ledger.window(0,2)['opening_cohort_cancellations']==0


def test_time_windows_do_not_look_forward():
    days=pd.date_range('2024-01-01','2024-03-31').strftime('%Y-%m-%d').tolist()
    conf={'point_lags':{'DOD':1,'WOW':7},'calendar_month_over_month':True,'previous_windows':[7,28],'rolling_windows':[7,14,28]}
    windows={(day,kind):(current,prev,width) for day,kind,current,prev,width in comparisons(days,conf)}
    assert windows['2024-01-14','PREVIOUS_7_DAYS']==((7,13),(0,6),None)
    assert windows['2024-01-07','ROLLING_7_DAYS']==((0,6),None,7)
    assert windows['2024-03-31','MOM_TO_DATE'][1][1]==-1
    assert windows['2024-01-01','DOD'][1]==(-1,-1)
    for (day,_),(current,previous,_) in windows.items():
        assert current[1]==days.index(day)
        assert previous is None or previous[1]<current[0]
    assert change(12,10)==(2,.2) and change(12,0)==(12,None)
    assert all(row[-1] for row in periods(days,'monthly'))
    assert not list(periods(days[1:],'weekly'))[0][-1]


def test_scenario_replay_isolated_and_inputs_unchanged(tmp_path):
    report=json.loads((ROOT/'logs/kpi_engine_run.json').read_text())
    assert len({r['run_id'] for r in report['scenarios']})==2
    tracked=list((ROOT/'data/raw').glob('*.csv'))+list((ROOT/'data/clean').glob('*.csv'))
    tracked+=list((ROOT/'data/processed/validated').glob('*.csv'))+[ROOT/'logs/data_quality_run.json']
    before={p:hash_file(p) for p in tracked}
    for record in report['scenarios']:
        s=record['scenario']; rebuilt=tmp_path/s
        meta,*_=build_scenario(ROOT,s,rebuilt)
        saved=ROOT/'data/processed/kpis'/s
        assert meta['run_id']==record['run_id']
        assert {p.name:hash_file(p) for p in rebuilt.glob('*.csv')}=={p.name:hash_file(p) for p in saved.glob('*.csv')}
    prod=pd.read_csv(tmp_path/'production/fact_kpi_daily.csv')
    base=pd.read_csv(tmp_path/'baseline/fact_kpi_daily.csv')
    assert prod.loc[prod.kpi_id.eq('sessions'),'status'].eq('UNAVAILABLE').all()
    assert base.loc[base.kpi_id.eq('sessions'),'status'].eq('AVAILABLE').all()
    assert prod.loc[prod.kpi_id.eq('spend') & prod.scope.eq('ALL'),'value'].isna().all()
    assert all(hash_file(p)==h for p,h in before.items())
