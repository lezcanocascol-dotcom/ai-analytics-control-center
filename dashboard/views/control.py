from pathlib import Path
from datetime import date
import streamlit as st
from dashboard.services import data,execution


def render(root,run):
    st.header('Workflow Control')
    st.caption('Local only. No shell, scheduled jobs, email, or inference call. Output is written to a separate local directory.')
    with st.form('workflow'):
        scenario=st.selectbox('Workflow scenario',data.SCENARIOS,index=data.SCENARIOS.index(run['scenario']))
        day=st.date_input('Analysis date',date.fromisoformat(run['analysis_date']));mode=st.selectbox('Report mode',['daily','weekly'],index=0 if run['reporting_mode']=='daily' else 1)
        operation=st.radio('Operation',['Dry run','Deterministic run']);ok=st.checkbox('I confirm running this local workflow'); submit=st.form_submit_button('Execute')
    if submit:
        with st.spinner('Checking or executing the existing workflow…'):
            try:st.session_state['workflow_result']=execution.workflow(root,scenario,day,mode,operation=='Dry run',ok)
            except (ValueError,OSError,RuntimeError) as e:st.error(str(e))
    result=st.session_state.get('workflow_result'); selected=run
    if result:
        st.json({k:v for k,v in result.items() if k!='folder'})
        if result.get('folder'):
            p=Path(result['folder']);relative=p.relative_to(root);a=data.read(root,relative/'audit.json');
            if a['scenario']==run['scenario']:selected=dict(a,path=str(relative))
            else:st.info('Switch to the matching scenario to view these artifacts.')
    st.caption(f"Artifact scope: {selected['scenario']} | {selected['analysis_date']} | {selected['run_id']}")
    for filename,mime in [('deliverables/report.html','text/html'),('deliverables/report.json','application/json'),('model_handoff.md','text/markdown')]:
        try:content=data.read_text(root,Path(selected['path'])/filename)
        except FileNotFoundError:continue
        st.download_button('Download '+Path(filename).name,content,Path(filename).name,mime=mime)
    if selected['execution_status']=='FAILED':st.error('Execution did not produce a complete report. Inspect the audit errors.');st.write(selected['errors'])
