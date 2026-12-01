"""Optimized presentation; the Phase 09 entry point remains unchanged."""
from pathlib import Path
import sys,sqlite3
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from dashboard.services import data
from dashboard.components09b.design import palette,context
from dashboard.views09b import executive,quality,performance,anomalies,insights,system,control

VIEWS=(executive,quality,performance,anomalies,insights,system,control)
ICONS=('dashboard','verified_user','monitoring','query_stats','lightbulb','speed','play_circle')
SLUGS=('overview','quality','performance','anomalies','insights','system','workflow')


def render_view(view,root=ROOT):
    cfg=data.read(root,'dashboard/config/dashboard.json'); runs=data.run_list(root)
    st.html('<div class="dcc-top">AI Analytics Control Center <span class="dcc-kicker"> / Synthetic portfolio</span></div>')
    def select(col,label,options,logical,**kwargs):
        saved=st.session_state.get(logical);index=options.index(saved) if saved in options else 0
        value=col.selectbox(label,options,index=index,key='widget-'+logical,**kwargs)
        st.session_state[logical]=value
        return value
    cols=st.columns([1.25,1,1.55]);scenario=select(cols[0],'Scenario',list(data.SCENARIOS),'scope-scenario',format_func=cfg['scenarios'].__getitem__)
    subset=data.active_runs(runs,scenario)
    if not subset:st.info('No runs available for this scenario.');return
    day=select(cols[1],'Analysis date',sorted({r['analysis_date'] for r in subset},reverse=True),f'scope-date-{scenario}')
    same=data.active_runs(subset,scenario,day); ids={r['run_id']:r for r in same}
    rid=select(cols[2],'Run ID',list(ids),f'scope-run-{scenario}-{day}',format_func=lambda x:f"{ids[x]['reporting_mode'].title()} · {x}")
    run=ids[rid]; packet=data.runfile(root,run,'deliverables/report.json') or {};metadata=packet.get('metadata',{});p=metadata.get('reporting_period',{})
    period=run['reporting_mode'].title()+(' · '+p['start']+' to '+p['end'] if p.get('start') and p.get('start')!=p.get('end') else '')
    context(cfg['scenarios'][scenario],day,period,run['execution_status'],rid)
    view.render(root,run)


def main(root=ROOT, test_view=None, premium=False):
    st.set_page_config(page_title='AI Analytics Control Center',layout='wide',page_icon=':material/dashboard:');palette()
    st.session_state['_premium_ui']=premium
    if premium:
        css=(ROOT/'dashboard/components09c/premium.css').read_text(encoding='utf-8')
        st.html(f'<style>{css}</style>')
    if test_view is not None:
        render_view(VIEWS[test_view],root);return
    if premium:
        with st.sidebar:
            st.html('<div class="premium-brand"><strong>Datos con criterio</strong><small>AI Analytics Control Center</small><span class="premium-credit">Hecho por Luis Derlis Lezcano</span></div>')
    else:
        st.sidebar.markdown('**Datos con criterio**  \nAI Analytics Control Center')
    pages=[st.Page(f'routes09b/{v.__name__.rsplit(".",1)[1]}.py',title=t,icon=f':material/{icon}:',url_path=slug,default=i==0) for i,(v,t,icon,slug) in enumerate(zip(VIEWS,data.PAGES,ICONS,SLUGS))]
    nav=st.navigation({'Analytics workspace':pages[:6],'Operations':pages[6:]},expanded=True)
    try:nav.run()
    except (OSError,ValueError,KeyError,sqlite3.Error) as e:
        st.error(f'Cannot display this selection: {e}');st.caption('Check local run artifacts and data contracts. No unavailable values were replaced.')
    st.sidebar.caption(('Local · Phase 09C' if premium else 'Local · Phase 09B')+' · Human review required')


if __name__=='__main__':main()
