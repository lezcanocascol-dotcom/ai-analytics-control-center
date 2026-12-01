from pathlib import Path
from datetime import date
import streamlit as st
from dashboard.services import data,execution

STAGES=[('Input',('input_validation',)),('Quality Gate',('data_quality','quality_gate')),('KPIs',('kpi_calculation',)),('Anomaly Detection',('hybrid_detection',)),('Evidence',('evidence_package',)),('Reporting',('report_generation',)),('Audit',('audit_logging',))]


def stage_state(entries,names,dry=False):
    if dry:return 'Planned · not executed'
    found={e['step']:e['status'] for e in entries if e['step'] in names};states=list(found.values())
    if 'FAILED' in states:return 'Failed'
    if len(found)==len(names) and all(s=='SUCCESS' for s in states):return 'Completed'
    return 'Incomplete' if found else 'Not recorded'


def render(root,run):
    st.header('Workflow Control')
    st.caption('Local deterministic workflow · No shell commands, email, scheduling or model endpoint')
    with st.form('workflow',border=True):
        c=st.columns(3)
        scenario=c[0].selectbox('Workflow scenario',data.SCENARIOS,index=data.SCENARIOS.index(run['scenario']))
        day=c[1].date_input('Analysis date',date.fromisoformat(run['analysis_date']));mode=c[2].selectbox('Report mode',['daily','weekly'],index=0 if run['reporting_mode']=='daily' else 1)
        operation=st.radio('Operation',['Dry run','Deterministic run'],horizontal=True);st.caption('Dry run validates the plan without writing a report. Deterministic run can generate or reuse local artifacts.')
        ok=st.checkbox('I confirm running this local workflow');submit=st.form_submit_button('Execute',type='primary')
    if submit:
        with st.spinner('Waiting for the local workflow result…'):
            try:st.session_state['workflow_result_09b']=execution.workflow(root,scenario,day,mode,operation=='Dry run',ok)
            except (ValueError,OSError,RuntimeError) as e:st.error(str(e))
    result=st.session_state.get('workflow_result_09b');selected=run;dry=bool(result and result['status']=='DRY_RUN')
    if result:
        st.write('Latest invocation:',result['status'].replace('_',' ').title())
        if result.get('folder'):
            p=Path(result['folder']);relative=p.relative_to(root);a=data.read(root,relative/'audit.json')
            if a['scenario']==run['scenario']:selected=dict(a,path=str(relative))
            else:st.info('Switch to the matching scenario to view these artifacts.')
    st.subheader('Execution stages');st.caption('Dry-run plan' if dry else f"Audit for {selected['scenario']} | {selected['analysis_date']} | {selected['run_id']}")
    for col,(label,names) in zip(st.columns(7),STAGES):
        with col.container(border=True):
            st.markdown('**'+label+'**');status=stage_state(selected['executed_steps'],names,dry);style={'Completed':'green','Failed':'red','Incomplete':'orange'}.get(status)
            st.markdown(f':{style}[{status}]' if style else status)
    with st.expander('Technical Execution Details'):
        if result:st.json({k:v for k,v in result.items() if k!='folder'})
        st.json({k:selected[k] for k in ('run_id','analysis_date','scenario','execution_status','executed_steps','errors')})
    st.subheader('Run artifacts');st.caption(f"Downloads: {selected['scenario']} | {selected['analysis_date']} | {selected['run_id']}")
    for col,(filename,mime) in zip(st.columns(3),[('deliverables/report.html','text/html'),('deliverables/report.json','application/json'),('model_handoff.md','text/markdown')]):
        try:content=data.read_text(root,Path(selected['path'])/filename)
        except FileNotFoundError:continue
        col.download_button('Download '+Path(filename).name,content,Path(filename).name,mime=mime)
    if selected['execution_status']=='FAILED':st.error('Execution did not produce a complete report. See the audit errors under Technical Execution Details.')
