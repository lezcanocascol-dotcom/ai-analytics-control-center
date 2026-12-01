from datetime import date
import json,sys
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from dashboard.services import data
from dashboard.components09b.design import PREFERENCE,state_tone
from dashboard.views09b.control import stage_state


def view(i):return AppTest.from_string(f'from dashboard.app_09b import main\nmain(test_view={i})',default_timeout=30).run()
def ok(x):assert not x.exception and not x.error


@pytest.mark.parametrize('i,title',list(enumerate(data.PAGES)))
def test_optimized_page(i,title):
    x=view(i);ok(x);assert title in [h.value for h in x.header]
    assert [w.label for w in x.selectbox[:3]]==['Scenario','Analysis date','Run ID']
    if i in (0,1,2,3,5):assert x.get('vega_lite_chart')


def test_native_navigation_and_kpi_display():
    x=AppTest.from_file(str(ROOT/'dashboard/app_09b.py'),default_timeout=30).run();ok(x)
    assert len(x.metric)==8 and any(m.value=='N/A' for m in x.metric)
    x.selectbox[0].set_value('baseline').run();ok(x);assert all(m.value!='N/A' for m in x.metric)
    x.switch_page('routes09b/quality.py').run();ok(x);assert x.header[0].value=='Data Quality Monitor';assert x.selectbox[0].value=='baseline'
    assert PREFERENCE['spend']=='neutral' and PREFERENCE['cpa']==PREFERENCE['cancellations']=='lower'
    assert state_tone('FAILED')=='bad'


def test_dates_and_stage_confirmation():
    x=view(2);x.date_input[0].set_value((date(2026,3,28),date(2026,3,31))).run();ok(x);assert len(x.dataframe[0].value)==4 and x.get('download_button')
    x=view(6);x.button[0].click().run();assert x.error
    x.checkbox[0].check();x.button[0].click().run();ok(x)
    assert any(json.loads(j.value).get('status')=='DRY_RUN' for j in x.json)
    assert [m.value for m in x.markdown].count('Planned · not executed')==7
    assert stage_state([{'step':'a','status':'SUCCESS'}],('a','b'))=='Incomplete'
    assert stage_state([{'step':'a','status':'FAILED'}],('a','b'))=='Failed'
