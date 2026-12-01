import pandas as pd
import streamlit as st
from dashboard.services import data
from dashboard.components.ui import choose,table,export


def render(root,run):
    st.header('Data Quality Monitor')
    st.warning('A high quality score does not authorize an input. Only the Quality Gate determines eligibility.')
    manifest=data.runfile(root,run,'quality_manifest.json')
    if not manifest:st.info('Quality stage is missing or incomplete.');return
    states=pd.DataFrame(manifest['sources']); source=choose('Source',states.source,'q-source')
    hist=data.optional(root,'logs/data_quality_run.json')
    if hist and hist['run_id']==manifest['run_id']:
        scores=data.read(root,'reports/data_quality_scores.csv','csv');states=states.merge(scores.loc[scores.dimension.eq('Overall'),['source','score']],on='source',how='left',validate='one_to_one')
    else:st.caption('No historical per-source score is attached to this exact quality run. Gate and record counts are available below.')
    table(data.exact_slice(states,{'source':source}))
    meta=data.runfile(root,run,'kpi_manifest.json') or {};st.write('Documented coverage gaps:',{k:v for k,v in meta.get('coverage_gaps',{}).items() if source is None or k==source})
    issues=data.runfile(root,run,'quality_issues.csv','csv')
    if not issues.empty:
        issues=data.exact_slice(issues,{'source':source});dim=choose('Quality dimension',issues.quality_dimension,'q-dim');sev=choose('Severity',issues.severity,'q-sev');issues=data.exact_slice(issues,{'quality_dimension':dim,'severity':sev})
    table(issues);export(issues,'quality issues','quality-'+run['run_id'])
    if not issues.empty:
        issue=st.selectbox('Inspect issue',issues.issue_id.tolist());st.json(issues.loc[issues.issue_id.eq(issue)].fillna('').iloc[0].to_dict())
    with st.expander('Rules and recorded corrections'):
        config=data.read(root,'config/data_quality_rules.json');table(pd.DataFrame(config['rules']))
        if hist and hist['run_id']==manifest['run_id']:
            corr=data.read(root,'logs/data_quality_corrections.csv','csv');table(data.exact_slice(corr,{'source':source}));export(data.exact_slice(corr,{'source':source}),'corrections','corrections')
        else:st.caption('Corrections are not separately archived for this run. See per-source correction counts.')
