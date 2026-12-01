import json
from pathlib import Path
import pandas as pd
import streamlit as st
from dashboard.services import data
from dashboard.components09b.design import table


def render(root,run):
    st.header('AI Business Insights');st.caption('Evidence-linked analysis · Not an inference endpoint')
    ai,v=data.accepted_ai(root,run);pkg=data.runfile(root,run,'evidence_package.json');attempts=run.get('ai_attempts',[])
    archive=False
    if not ai:
        alt,p,v=data.phase06_ai(root,run['scenario'])
        st.info('No automatically validated draft attached to this run.')
        if alt and st.checkbox('Show separately labeled archived Phase 06 briefing'):
            ai,pkg=alt,p;archive=True
    if ai and pkg:
        title=f"Archived analysis · {ai['analysis_date']} · {ai['analysis_id']}" if archive else 'Current run · Automatically validated draft'
        if archive:st.warning(title+' · Not a result of the selected run.')
        c1,c2=st.columns([2,1]);
        with c1.container(border=True):st.subheader('Executive Summary');st.write(ai['executive_summary'])
        with c2.container(border=True):st.subheader('Human Review');st.markdown(':orange[Required]');st.caption('Automated validation does not establish semantic truth or human approval.');st.caption(v['status'].replace('_',' ').title())
        idx={r['evidence_id']:r for r in pkg['evidence']}
        left,right=st.columns([1.25,1]);
        with left:
            st.subheader('Verified Facts');st.caption('Typed claims checked against the supplied evidence; review remains required.')
            for f in ai['verified_findings']:
                with st.container(border=True):
                    st.write(f['statement']);table(pd.DataFrame(f['numeric_claims']))
                    with st.expander('Evidence · '+f['finding_id']):st.json([idx[k] for k in f['evidence_ids'] if k in idx])
        with right:
            with st.container(border=True):st.subheader('Hypotheses');st.caption('Not confirmed');table(pd.DataFrame(ai['hypotheses']))
            with st.container(border=True):st.subheader('Recommended Actions');st.caption('Proposed investigations only');table(pd.DataFrame(ai['recommended_actions']))
        with st.expander('Limitations, missing information and investigations'):
            st.json({k:[idx.get(i,{'evidence_id':i}) for i in ai[k]] for k in ('unavailable_metrics','data_quality_warnings','limitations')});st.write(ai['unresolved_questions']);table(pd.DataFrame(ai['incident_investigations']))
        st.download_button('Download AI draft JSON',json.dumps(ai,indent=2,ensure_ascii=False),f"{ai['analysis_id']}.json",mime='application/json')
    with st.expander('Validation history · accepted and rejected'):
        st.subheader('Selected run');table(pd.DataFrame(attempts));a=data.optional(root,'logs/ai_reliability_results.json')
        if a:
            st.subheader('Separate Phase 08 reliability study · this scenario');table(pd.DataFrame([x for x in a['attempts'] if x['scenario']==run['scenario']]))
    try:
        h=data.read_text(root,Path(run['path'])/'model_handoff.md')
        st.download_button('Download evidence handoff for Nod',h,'model_handoff.md',mime='text/markdown')
        st.caption('Open the handoff in Nod. No connection is made from Streamlit. Validate the original reply through the existing submit-ai workflow.')
    except FileNotFoundError:st.info('This run has no evidence handoff.')
