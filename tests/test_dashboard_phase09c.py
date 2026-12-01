"""Exercise the incremental entry point without modifying historical data."""
from datetime import date
import json,sys
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))


def app():return AppTest.from_file(str(ROOT/'dashboard/app_09c.py'),default_timeout=30).run()
def widget(xs,name):return next(x for x in xs if x.label==name)
def verify(x):assert not x.exception and not x.error


def test_theme_and_native_navigation():
    x=app(); verify(x)
    code=' '.join(h.proto.body for h in x.get('html'));assert 'Hecho por Luis Derlis Lezcano' in code and '#0A2020' in code
    assert any(m.value=='N/A' for m in x.metric)
    widget(x.selectbox,'Scenario').set_value('baseline').run();verify(x)
    widget(x.selectbox,'Analysis date').set_value('2026-03-29').run();verify(x)
    for key in ('quality','performance','anomalies','insights','system','control','executive'):
        x.switch_page(f'routes09b/{key}.py').run();verify(x);assert widget(x.selectbox,'Scenario').value=='baseline';assert widget(x.selectbox,'Analysis date').value=='2026-03-29'


def test_filters_and_export_controls():
    x=app().switch_page('routes09b/performance.py').run();verify(x)
    widget(x.date_input,'Date range').set_value((date(2026,3,28),date(2026,3,31))).run();verify(x)
    assert len(x.dataframe[0].value)==4 and len(x.get('download_button'))==2
    x.switch_page('routes09b/anomalies.py').run();verify(x)
    widget(x.selectbox,'Severity').set_value('CRITICAL').run();verify(x)
    assert set(x.dataframe[0].value.severity)=={'CRITICAL'}
    widget(x.radio,'View').set_value('Detector comparison').run();verify(x)
    assert x.get('download_button')


def test_workflow_explicit_confirmation_and_planned_stages():
    x=app().switch_page('routes09b/control.py').run();verify(x)
    assert len(x.get('download_button'))==3
    widget(x.button,'Execute').click().run();assert x.error
    x.checkbox[0].check();widget(x.button,'Execute').click().run();verify(x)
    assert any(json.loads(j.value).get('status')=='DRY_RUN' for j in x.json)
    assert [m.value for m in x.markdown].count('Planned · not executed')==7


def test_deterministic_run_and_reuse_in_isolated_output(tmp_path,monkeypatch):
    from dashboard.services import execution
    monkeypatch.setattr(execution,'resolve',lambda root,rel:tmp_path/'local')
    args=(ROOT,'production','2026-03-31','daily',False,True)
    fresh=execution.workflow(*args);replay=execution.workflow(*args)
    assert fresh['status']=='PARTIAL_SUCCESS' and replay['status']=='REUSED'
    assert fresh['run_id']==replay['run_id']
    p=Path(fresh['folder']);assert (p/'deliverables/report.html').stat().st_size>0
    assert (p/'model_handoff.md').stat().st_size>0
    audit=json.loads((p/'audit.json').read_text());assert audit['source_availability']['ga4_daily']=='FAILED'
