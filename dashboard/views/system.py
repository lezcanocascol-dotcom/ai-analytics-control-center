import pandas as pd
import streamlit as st
from dashboard.services import data
from dashboard.components.ui import table,chart,export


def render(root,run):
    st.header('System Performance');st.caption('Selected run and a separately labeled Phase 08 baseline benchmark. No live hardware extrapolation.')
    st.subheader('Selected run stages');table(pd.DataFrame(run['executed_steps']))
    b=data.read(root,'logs/benchmark_run.json');s=data.read(root,'logs/scalability_results.json')
    mode=st.selectbox('Benchmark reporting mode',['daily','weekly']); rows=pd.DataFrame([x for x in b['trials'] if x['mode']==mode]);fresh=rows.loc[rows.status.eq('SUCCESS')].copy();fresh['trial']=pd.to_numeric(fresh.trial)
    chart(fresh,'trial',['wall_seconds','engine_seconds']);table(rows.drop(columns=['stages','errors'],errors='ignore'));export(rows.drop(columns=['stages','errors'],errors='ignore'),'benchmark trials','benchmark-'+mode)
    table(pd.DataFrame([dict(metric=k,**v) for k,v in b['summary'][mode].items()]));st.subheader('Scalability and memory')
    f=pd.DataFrame(s); chart(f,'input_rows',['wall_seconds'],key='scale-time');chart(f,'input_rows',['peak_rss_mib'],key='scale-rss');table(f[['input_rows','processed_rows','wall_seconds','peak_rss_mib','rows_per_second','status']]);export(f[['input_rows','processed_rows','wall_seconds','peak_rss_mib','rows_per_second','status']],'scalability','scale')
    st.subheader('AI validation and retry outcomes');a=data.read(root,'logs/ai_reliability_results.json');st.json(a['totals']);st.caption('Real attempts and forced fallback fixtures are not pooled. Fallback demonstration: archived production run D.')
    st.subheader('Test evidence and costs');st.code(data.read_text(root,'logs/pytest_phase08.txt').split('=============================== warnings')[0].strip());st.caption('No paid services are required. Model interpretation is separate through existing Nod access. Human time savings: PENDING_MEASUREMENT.')
