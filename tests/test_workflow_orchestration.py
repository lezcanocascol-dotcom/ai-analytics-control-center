"""Independent tests of workflow output, time boundaries, and failure paths."""
from pathlib import Path
import sys
import pandas as pd
import pytest
from openpyxl import load_workbook
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from workflow_orchestrator import ROOT,start,diagnostic
from workflow_state import load
from workflow_inputs import plan,stage
from execution_registry import reserve
from incident_registry import observe,decide
from ai_retry_manager import submit
from html_report_builder import table
from holdout_evaluation import verify


def demo(key):
    info=load(ROOT/f'reports/workflow_demo/{key}.json');return ROOT/'reports/workflow'/info['run_id'].rsplit('-',1)[0]/info['run_id'].rsplit('-',1)[1]


def test_dry_run_and_date_validation(tmp_path):
    assert start(ROOT,'baseline','2026-03-29','weekly','Europe/Madrid',dry=True,output=tmp_path)['status']=='DRY_RUN'
    assert not list(tmp_path.iterdir())
    with pytest.raises(ValueError):start(ROOT,'baseline','2026-03-31','weekly','Europe/Madrid',dry=True)
    with pytest.raises(ValueError):start(ROOT,'baseline','2026-04-04','daily','Europe/Madrid',dry=True)


def test_cutoff_truncates_native_inputs_and_calendar(tmp_path):
    day='2026-02-01';inputs=plan(ROOT,'production',day);stage(ROOT,tmp_path,inputs,day)
    for fname,field in [('ga4_daily','date'),('crm_subscriptions','transaction_date')]:
        data=pd.read_csv(tmp_path/f'data/raw/{fname}.csv');assert data[field].max()<=day
    assert pd.read_csv(tmp_path/'data/reference/dim_date.csv').date.max()==day
    a=demo('D');facts=pd.read_csv(a/'kpis/fact_kpi_daily.csv');e=pd.read_csv(a/'detector/signals.csv')
    assert facts.period_end.max()=='2026-03-15' and e.date.max()<='2026-03-15' and e.history_last.lt(e.date).all()


def test_gate_execution_order_and_audit():
    p=demo('A');audit=load(p/'audit.json');row={x['evidence_id']:x for x in load(p/'scorecard.json')}
    assert audit['execution_status']=='PARTIAL_SUCCESS' and audit['source_availability']['ga4_daily']=='FAILED'
    assert audit['processed_records']['google_ads_daily']==0 and row['P-spend-ALL']['current_value'] is None
    assert row['P-spend-meta_ads_daily']['current_value']>0
    assert [s['step'] for s in audit['executed_steps']][:6]==['input_validation','data_quality','quality_gate','kpi_calculation','hybrid_detection','evidence_package']
    assert all(s['seconds']>=0 for s in audit['executed_steps']) and audit['completed_at']
    assert diagnostic(p,'quality_gate')['details']['quality_run_id']==audit['quality_run_id']


def test_retry_bound_and_original_bytes(tmp_path):
    for i in range(3):
        verdict=submit(tmp_path,b'{"invalid":',{}, {},2,fixture=True)
        assert verdict['ordinal']==i+1 and verdict['simulation_fixture']
        assert (tmp_path/f'attempt_{i+1:02}/original_response.txt').read_bytes()==b'{"invalid":'
    assert verdict['state']=='FALLBACK'
    with pytest.raises(ValueError):submit(tmp_path,b'{}',{}, {},2)
    r=load(demo('D')/'ai_attempts/attempt_03/release/deliverables/report.json')
    assert r['ai'] is None and r['metadata']['release_status']=='AI_VALIDATION_FAILED' and r['metadata']['execution_status']=='PARTIAL_SUCCESS'


def test_idempotence_and_revision_no_overwrite(tmp_path):
    p,fresh=reserve(tmp_path,'key');assert fresh
    (p/'old.txt').write_text('kept');q,fresh=reserve(tmp_path,'key');assert p==q and not fresh
    r,fresh=reserve(tmp_path,'key',True);assert r!=p and fresh and (p/'old.txt').read_text()=='kept'
    assert load(ROOT/'reports/workflow_demo/A.json')['run_id']==load(ROOT/'reports/workflow_demo/E.json')['run_id']


def test_incident_human_lifecycle_never_auto_resolves():
    rows=[dict(incident_id='sample',first_detection_date='2026-01-03',end_date='2026-01-03',source='CRM',kpi_id='revenue',severity='CRITICAL')]
    db=observe({},rows,'baseline','run'); item=next(iter(db.values()));assert item['status']=='OPEN'
    observe(db,[],'baseline','subsequent');assert item['status']=='OPEN'
    with pytest.raises(ValueError):decide(item,'RESOLVED','reviewer','note','Europe/Madrid')
    for state in ('UNDER_REVIEW','RESOLVED','REOPENED'):decide(item,state,'reviewer','checked evidence','Europe/Madrid')
    assert item['status']=='REOPENED' and len(item['history'])==3


def test_files_formats_and_weekly_grain():
    folder=demo('F');deliver=folder/'deliverables';r=load(deliver/'report.json')
    assert r['metadata']['reporting_period']=={'start':'2026-03-23','end':'2026-03-29'}
    row=next(x for x in r['scorecard'] if x['evidence_id']=='P-ctr-ALL')
    facts=pd.read_csv(folder/'kpis/fact_kpi_weekly.csv');fact=facts.loc[facts.period_end.eq('2026-03-29')&facts.scope.eq('ALL')&facts.kpi_id.eq('ctr')].iloc[0]
    assert row['current_value']==pytest.approx(fact.numerator/fact.denominator,abs=1e-10)
    assert '#50FBB7' in (deliver/'report.html').read_text() and '&lt;script&gt;' in table(['test'],[['<script>']])
    with_fixture=load(demo('B')/'ai_attempts/attempt_01/validation.json');assert with_fixture['numeric_errors']==0 and not with_fixture['simulation_fixture']
    wb=load_workbook(deliver/'report.xlsx',read_only=True);assert len(wb.sheetnames)>=10;wb.close()
    assert (deliver/'report.md').stat().st_size>100 and (deliver/'email_summary_unsent.md').is_file()


def test_prior_freezes_intact():
    for f in ('detector_v2_frozen.json','detector_v3_frozen.json'):verify(ROOT,ROOT/'logs'/f)
