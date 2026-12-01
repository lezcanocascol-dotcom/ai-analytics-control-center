"""AI Analytics Control Center, a local supervised analytics portfolio."""
from pathlib import Path
import sys
import sqlite3
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from dashboard.services import data
from dashboard.views import executive,quality,performance,anomalies,insights,system,control

RENDER=dict(zip(data.PAGES,(executive,quality,performance,anomalies,insights,system,control)))


def main(root=ROOT):
    st.set_page_config(page_title='AI Analytics Control Center',layout='wide')
    st.title('AI Analytics Control Center');st.caption('Datos con criterio · local portfolio demonstration · synthetic historical data')
    try:
        cfg=data.read(root,'dashboard/config/dashboard.json'); runs=data.run_list(root)
        selected=st.sidebar.radio('Navigation',data.PAGES)
        scenario=st.sidebar.selectbox('Scenario',data.SCENARIOS,format_func=cfg['scenarios'].__getitem__)
        subset=data.active_runs(runs,scenario)
        if not subset:st.info('No runs available for this scenario.');return
        day=st.sidebar.selectbox('Analysis date',sorted({r['analysis_date'] for r in subset},reverse=True))
        same=data.active_runs(subset,scenario,day); ids={r['run_id']:r for r in same}
        rid=st.sidebar.selectbox('Run ID',list(ids),format_func=lambda x:f"{ids[x]['reporting_mode']} · {x}");run=ids[rid]
        st.caption(f"{cfg['scenarios'][scenario]} | Analysis date {day} | {run['reporting_mode'].title()} | {run['execution_status']}")
        RENDER[selected].render(root,run)
    except (OSError,ValueError,KeyError,sqlite3.Error) as e:
        st.error(f'Cannot display this selection: {e}');st.caption('Check the local run artifacts and dashboard data contracts. No unavailable metric was substituted.')


if __name__=='__main__':main()
