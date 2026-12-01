"""Independent checks of benchmarking, recovery, immutable inputs and local data contracts."""
import hashlib,json,sys
from pathlib import Path
import pandas as pd
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from phase08_benchmark import ROOT,stats
from workflow_state import load
from persistent_incident_registry import connect,ingest,review,view
import workflow_orchestrator as wf
from phase08_reliability import evaluate


def test_fresh_benchmarks_and_scalability():
    b=load(ROOT/'logs/benchmark_run.json');s=load(ROOT/'logs/scalability_results.json')
    for mode in ('daily','weekly'):
        f=[r for r in b['trials'] if r['mode']==mode and r['trial']!='replay']
        assert len(f)==5 and all(r['status']=='SUCCESS' for r in f)
        assert stats([r['wall_seconds'] for r in f])==b['summary'][mode]['wall_seconds']
        assert next(r for r in b['trials'] if r['mode']==mode and r['trial']=='replay')['status']=='REUSED'
    assert len({r['seed'] for r in s})==5 and len({r['input_hash'] for r in s})==5
    assert all(r['status']=='SUCCESS' and r['processed_rows']>0 and r['peak_rss_mib']>0 for r in s)


def test_recovery_after_injected_module_failure(tmp_path,monkeypatch):
    real=wf.analyze;before={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in (ROOT/'data/clean').glob('*.csv')}
    def fail(*args):raise RuntimeError('Controlled detector failure')
    with monkeypatch.context() as m:
        m.setattr(wf,'analyze',fail);bad=wf.start(ROOT,'baseline','2026-01-21','daily','Europe/Madrid',output=tmp_path)
    assert wf.analyze is real
    a=Path(bad['folder']);before_fail=(a/'audit.json').read_bytes()
    assert bad['status']=='FAILED' and 'Controlled detector failure' in bad['errors'][0] and not (a/'deliverables').exists()
    b=wf.start(ROOT,'baseline','2026-01-21','daily','Europe/Madrid',output=tmp_path,reprocess=True)
    assert b['status']=='SUCCESS' and b['run_id']!=bad['run_id'] and (a/'audit.json').read_bytes()==before_fail
    assert before=={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in before}
    assert wf.start(ROOT,'baseline','2026-01-21','daily','Europe/Madrid',output=tmp_path)['run_id']==b['run_id']


def test_sqlite_history_and_scenario_separation(tmp_path):
    db=connect(tmp_path/'registry.sqlite3');r=dict(incident_id='old',source='crm',kpi_id='revenue',segment='{}',direction='down',severity='CRITICAL',first_detection_date='2026-01-02',end_date='2026-01-02')
    for s in ('baseline','production'):ingest(db,s,'run-a',[r],'incidents.csv')
    k=list(view(db,'production'))[0]['incident_id'];review(db,'production',k,'UNDER_REVIEW','fixture reviewer','investigating')
    review(db,'production',k,'RESOLVED','fixture reviewer','documented');ingest(db,'production','run-b',[dict(r,end_date='2026-01-03')],'incidents.csv')
    ingest(db,'production','run-b',[r],'incidents.csv');ingest(db,'production','run-c',[],'incidents.csv')
    p=list(view(db,'production'))[0];b=list(view(db,'baseline'))[0]
    assert p['current_status']=='RESOLVED' and b['current_status']=='OPEN' and p['last_detected_at']=='2026-01-03'
    assert p['related_run_ids']==['run-a','run-b'] and db.execute('SELECT count(*) FROM history').fetchone()[0]==2
    db.close()


def test_dashboard_contracts_and_missing_grain():
    p=ROOT/'data/processed/phase08/dashboard';catalog=load(p/'availability_catalog.json')
    assert len(catalog['runs'])==5 and len({r['run_id'] for r in catalog['runs']})==5
    rows=load(p/'marketing_business_performance.json')
    assert all(r['current_value'] is None for r in rows if r['status']!='AVAILABLE')
    assert any(r['campaign'] is not None for r in load(p/'anomaly_detection_center.json'))


def test_ai_retry_fallback_artifacts_and_reproducibility():
    d=ROOT/load(ROOT/'reports/workflow_demo/D.json')['folder']
    a=load(d/'audit.json');assert [x['state'] for x in a['ai_attempts']]==['RETRY_AVAILABLE','RETRY_AVAILABLE','FALLBACK']
    assert all(x['simulation_fixture'] for x in a['ai_attempts'])
    assert load(d/'ai_attempts/attempt_03/release/deliverables/report.json')['ai'] is None
    real=load(ROOT/'logs/ai_reliability_results.json');assert real['totals']['attempts']==len(real['attempts']) and not any(x['simulation_fixture'] for x in real['attempts'])


def test_observed_e2e_source_quality_and_unavailable_metrics():
    def run(k):return ROOT/load(ROOT/f'reports/workflow_demo/{k}.json')['folder']
    a,b,c=run('A'),run('B'),run('C')
    qa=pd.read_csv(a/'quality_issues.csv'); assert {'DQ03','DQ17','DQ18'}<=set(qa.rule_id)
    assert load(a/'audit.json')['execution_status']=='PARTIAL_SUCCESS'
    assert load(b/'audit.json')['execution_status']=='SUCCESS'
    assert any(r['kpi_id']=='session_conversion_rate' and r['current_value'] is None for r in load(b/'scorecard.json'))
    assert load(c/'audit.json')['detected_incidents']>0
