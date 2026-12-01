"""Independent app and service tests; the historical registry must not change."""
from datetime import date
import hashlib,io,json,shutil,sys
from pathlib import Path
import pandas as pd
import pytest
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from dashboard.services import data,execution,review
from dashboard.components.ui import export_bytes


def app():return AppTest.from_file(str(ROOT/'dashboard/app.py'),default_timeout=30).run()
def ok(x):assert not x.exception and not x.error


def test_runs_and_scenario_contract():
    c=data.catalog(ROOT); rows=data.run_list(ROOT);assert {r['scenario'] for r in rows}==set(data.SCENARIOS)
    for s in data.SCENARIOS:assert {r['scenario'] for r in data.active_runs(rows,s)}=={s}
    assert len(c['runs'])==5


def test_exact_ratio_and_blocked_null():
    runs=data.active_runs(data.run_list(ROOT),'production');run=runs[0];f=data.runfile(ROOT,run,'kpis/fact_kpi_daily.csv','csv')
    assert data.authorized_trend(f,'ctr','ALL').value.isna().all()
    r=data.authorized_trend(f,'ctr','meta_ads_daily','2026-03-28','2026-03-31');assert len(r)==4
    valid=r.loc[r.status.eq('AVAILABLE')]; assert len(valid) and (valid.value-valid.numerator/valid.denominator).abs().max()<1e-9


def test_app_navigation_and_scenario_control():
    x=app();ok(x);assert len(x.metric)==8 and x.get('vega_lite_chart');assert any(m.value=='N/A' for m in x.metric)
    for name in data.PAGES:
        x.sidebar.radio[0].set_value(name).run();ok(x);assert name in [h.value for h in x.header]
    x.sidebar.selectbox[0].set_value('baseline').run();x.sidebar.radio[0].set_value('Executive Overview').run();ok(x)
    assert len(x.metric)==8 and not any(m.value=='N/A' for m in x.metric)
    x.sidebar.selectbox[1].set_value('2026-03-29').run();ok(x)
    assert any('2026-03-29' in c.value and 'Weekly' in c.value for c in x.caption)


def test_anomaly_investigation_and_filtered_kpi_ui():
    x=app();x.sidebar.radio[0].set_value('Anomaly Detection Center').run();ok(x)
    assert x.get('vega_lite_chart') and any(w.label=='Investigate incident' for w in x.selectbox)
    x.sidebar.radio[0].set_value('Marketing & Business Performance').run();ok(x)
    target=next(w for w in x.date_input if w.label=='Date range');target.set_value((date(2026,3,28),date(2026,3,31))).run();ok(x)
    assert len(x.dataframe[0].value)==4 and x.get('download_button')


def test_ui_dry_run_requires_confirmation():
    x=app();x.sidebar.radio[0].set_value('Workflow Control').run();x.button[0].click().run();assert any('Confirm' in e.value for e in x.error)
    x.checkbox[0].check();x.button[0].click().run();ok(x)
    assert any(json.loads(j.value).get('status')=='DRY_RUN' for j in x.json)
    with pytest.raises(ValueError):execution.workflow(ROOT,'invalid','2026-03-31','daily',True,True)


def test_sandbox_actions_and_unchanged_original(tmp_path):
    orig=tmp_path/data.REG;orig.parent.mkdir(parents=True);shutil.copyfile(ROOT/data.REG,orig);baseline=hashlib.sha256(orig.read_bytes()).digest()
    run=data.active_runs(data.run_list(ROOT),'production')[0]; item=data.episode_rows(tmp_path,run)[0]; eid=item['incident_id']
    with pytest.raises(PermissionError):review.create_copy(tmp_path,False)
    sandbox=review.create_copy(tmp_path,True);assert orig!=sandbox
    with pytest.raises(PermissionError):review.apply(tmp_path,'production',eid,'Mark as under review','Tester','Fixture',True)
    for action,state in [('Mark as under review','UNDER_REVIEW'),('Confirm incident','UNDER_REVIEW'),('Add reviewer notes','UNDER_REVIEW'),('Resolve incident','RESOLVED'),('Reopen incident','REOPENED'),('Mark as under review','UNDER_REVIEW'),('Dismiss incident','DISMISSED_BY_REVIEWER')]:
        assert review.apply(tmp_path,'production',eid,action,'Tester','Fixture notes',True,False)==state
    rows=review.events(tmp_path,'production',eid);assert len(rows)==7 and rows[1]['action']=='Confirm incident'
    assert len(data.episode_history(sandbox,'production',eid))==5 and not review.events(tmp_path,'baseline',eid)
    assert hashlib.sha256(orig.read_bytes()).digest()==baseline


def test_export_and_cache_invalidation(tmp_path):
    f=pd.DataFrame({'value':[4.3],'notes':['=1+1']}); c,x=export_bytes(f);assert b"'=1+1" in c
    w=load_workbook(io.BytesIO(x),read_only=True);assert list(w.active.values)[1]==(4.3,"'=1+1");w.close()
    p=tmp_path/'t.json';p.write_text('{"k":1}');assert data.read(tmp_path,'t.json')['k']==1
    p.write_text('{"k":22}');assert data.read(tmp_path,'t.json')['k']==22
    assert data.optional(tmp_path,'missing.json') is None
    with pytest.raises(ValueError):data.resolve(tmp_path,'../outside')


def test_workflow_busy_lock_prevents_parallel_execution(tmp_path):
    import sqlite3
    out=tmp_path/data.LOCAL/'workflow';out.mkdir(parents=True)
    with sqlite3.connect(out/'workflow_lock.sqlite3') as held:
        held.execute('BEGIN EXCLUSIVE')
        with pytest.raises(RuntimeError,match='Another workflow'):
            execution.workflow(tmp_path,'baseline','2026-03-31','daily',False,True)
