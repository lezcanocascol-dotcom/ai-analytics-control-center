import pandas as pd
import streamlit as st
from dashboard.services import data
from dashboard.components09b.design import choose,table,export,bars


def render(root,run):
    st.header('Data Quality Monitor')
    manifest=data.runfile(root,run,'quality_manifest.json')
    if not manifest:st.info('Quality stage is missing or incomplete.');return
    states=pd.DataFrame(manifest['sources']);hist=data.optional(root,'logs/data_quality_run.json'); exact=hist and hist['run_id']==manifest['run_id']
    values=[('Input records',states.input_rows.sum(min_count=1)),('Validated',states.validated_rows.sum(min_count=1)),('Quarantined',states.quarantine_rows.sum(min_count=1)),('Failed sources',int(states.gate.eq('FAILED').sum())),('Enabled rules',manifest['rule_count']),('Detected issues',manifest['issue_count'])]
    for c,(label,value) in zip(st.columns(6),values):c.metric(label,'N/A' if pd.isna(value) else f'{int(value):,}',border=True)
    if states.input_accounting.ne('PARSED_ROWS').any():st.caption('Input count is partial where a source could not be parsed.')
    st.warning('A high quality score does not authorize an input. KPI ineligibility and full-source quarantine are separate states.')
    if exact:
        scores=data.read(root,'reports/data_quality_scores.csv','csv');states=states.merge(scores.loc[scores.dimension.eq('Overall'),['source','score']],on='source',how='left',validate='one_to_one')
    else:st.caption('No per-source score is attached to this exact quality run.')
    left,right=st.columns(2)
    with left:
        st.subheader('Source decisions');cols=st.columns(2)
        for i,r in enumerate(states.to_dict('records')):
            with cols[i%2].container(border=True):
                st.markdown('**'+r['source'].replace('_',' ').title()+'**');status={'PASSED':':green[Passed]','PASSED_WITH_WARNINGS':':orange[Passed with warnings]','FAILED':':red[Failed]'}.get(r['gate'],r['gate']);st.markdown(status)
                st.caption(('KPI eligible' if r['kpi_eligible'] else 'KPI ineligible')+' · '+('Whole source quarantined' if r['source_blocked'] else 'Not fully quarantined'))
                if exact and pd.notna(r['score']):st.caption(f"Score: {r['score']:.4f} / 100")
    with right:
        st.subheader('Validated and quarantined by source');f=states[['source','validated_rows','quarantine_rows']].rename(columns={'validated_rows':'Validated','quarantine_rows':'Quarantined'}).melt(id_vars='source',var_name='Outcome',value_name='Count');bars(f,'source','Count',color='Outcome',key='quality-counts')
    with st.expander('Issue filters and individual investigation'):
        c=st.columns(3);issues=data.runfile(root,run,'quality_issues.csv','csv')
        with c[0]:source=choose('Source',states.source,'q-source')
        if not issues.empty:
            issues=data.exact_slice(issues,{'source':source})
            with c[1]:dim=choose('Quality dimension',issues.quality_dimension,'q-dim')
            with c[2]:sev=choose('Severity',issues.severity,'q-sev')
            issues=data.exact_slice(issues,{'quality_dimension':dim,'severity':sev})
        table(issues);export(issues,'quality issues','quality-'+run['run_id'])
        if not issues.empty:
            issue=st.selectbox('Inspect issue',issues.issue_id.tolist());st.json(issues.loc[issues.issue_id.eq(issue)].fillna('').iloc[0].to_dict())
    with st.expander('Technical Details · coverage, rules and corrections'):
        table(data.exact_slice(states,{'source':source}));meta=data.runfile(root,run,'kpi_manifest.json') or {};st.json({k:v for k,v in meta.get('coverage_gaps',{}).items() if source is None or k==source})
        table(pd.DataFrame(data.read(root,'config/data_quality_rules.json')['rules']))
        if exact:
            corr=data.exact_slice(data.read(root,'logs/data_quality_corrections.csv','csv'),{'source':source});table(corr);export(corr,'corrections','corrections')
        else:st.caption('Detailed corrections not archived for this run; see source correction counts.')
