import json
import pandas as pd
import streamlit as st
from dashboard.services import data
from dashboard.components.ui import table


def render(root,run):
    st.header('AI Business Insights');st.warning('Automatically validated drafts are not human-approved conclusions. This app does not invoke ChatGPT.')
    ai,v=data.accepted_ai(root,run);pkg=data.runfile(root,run,'evidence_package.json');attempts=run.get('ai_attempts',[])
    if not ai:
        alt,p,v=data.phase06_ai(root,run['scenario'])
        if alt and st.checkbox('Show separately labeled archived Phase 06 briefing'):
            ai,pkg=alt,p;st.caption(f"Archived analysis {ai['analysis_id']} · {ai['analysis_date']} · same scenario, separate run")
        else:st.info('No validated interpretation attached to this run.')
    if ai and pkg:
        st.subheader('Executive summary');st.write(ai['executive_summary']);st.caption(v['status'])
        st.subheader('Evidence-linked findings');idx={r['evidence_id']:r for r in pkg['evidence']}
        for f in ai['verified_findings']:
            st.write(f['statement']);table(pd.DataFrame(f['numeric_claims']))
            with st.expander('Evidence · '+f['finding_id']): st.json([idx[k] for k in f['evidence_ids'] if k in idx])
        st.subheader('Hypotheses · not confirmed');table(pd.DataFrame(ai['hypotheses']))
        st.subheader('Recommended investigations');table(pd.DataFrame(ai['recommended_actions']));table(pd.DataFrame(ai['incident_investigations']))
        st.subheader('Limitations and missing information');st.json({k:[idx.get(i,{'evidence_id':i}) for i in ai[k]] for k in ('unavailable_metrics','data_quality_warnings','limitations')});st.write(ai['unresolved_questions'])
        st.download_button('Download AI draft JSON',json.dumps(ai,indent=2,ensure_ascii=False),f"{ai['analysis_id']}.json",mime='application/json')
    st.subheader('Application run validation attempts');table(pd.DataFrame(attempts))
    a=data.optional(root,'logs/ai_reliability_results.json')
    if a:
        st.subheader('Separate Phase 08 reliability study · filtered to this scenario');table(pd.DataFrame([x for x in a['attempts'] if x['scenario']==run['scenario']]))
    try:
        h=data.read_text(root,data.Path(run['path'])/'model_handoff.md')
        st.download_button('Download evidence handoff for Nod',h,'model_handoff.md',mime='text/markdown')
        st.caption('Open the handoff in Nod. Do not send raw rows or label files. Save the original reply and validate with the existing submit-ai command before using it.')
    except FileNotFoundError:st.info('This run has no evidence handoff.')
