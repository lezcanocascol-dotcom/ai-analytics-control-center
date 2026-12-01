import re
import pandas as pd
import streamlit as st
from dashboard.services import data
from dashboard.components09b.design import table,chart,export,bars,display_label


def render(root,run):
    st.header('System Performance');st.caption('Local benchmark evidence · no extrapolation to production hardware')
    b=data.read(root,'logs/benchmark_run.json');s=data.read(root,'logs/scalability_results.json');a=data.read(root,'logs/ai_reliability_results.json')['totals'];f=pd.DataFrame(s)
    tests=data.read_text(root,'logs/pytest_phase09.txt'); m=re.search(r'(\d+) passed',tests)
    metrics=[('Daily median',f"{b['summary']['daily']['wall_seconds']['median']:.2f} s"),('Weekly median',f"{b['summary']['weekly']['wall_seconds']['median']:.2f} s"),('Max tested records',f"{int(f.input_rows.max()):,}"),('Peak memory',f"{f.peak_rss_mib.max():,.2f} MiB"),('Phase 09 tests',m[1]+' passed' if m else 'See log'),('AI checks',f"{a['accepted']} / {a['attempts']} passed")]
    for col,(k,v) in zip(st.columns(6),metrics):col.metric(k,v,border=True)
    c1,c2=st.columns(2)
    with c1:
        st.subheader('Selected run · time by stage');f1=pd.DataFrame(run['executed_steps']);f1=f1.dropna(subset=['seconds']) if 'seconds' in f1 else pd.DataFrame()
        if not f1.empty:f1['Stage']=f1.step.map(display_label)
        bars(f1,'Stage','seconds',label='Seconds',key='sys-stages')
    with c2:
        st.subheader('Benchmark trials');mode=st.selectbox('Reporting mode',['daily','weekly']); rows=pd.DataFrame([x for x in b['trials'] if x['mode']==mode]);fresh=rows.loc[rows.status.eq('SUCCESS')].copy();fresh['trial']=pd.to_numeric(fresh.trial)
        chart(fresh,'trial',['wall_seconds','engine_seconds'],unit='Elapsed (s)',key='sys-runs')
    c1,c2=st.columns(2)
    with c1:
        st.subheader('Scalability and memory');tab1,tab2=st.tabs(['Time','Memory'])
        with tab1:chart(f,'input_rows',['wall_seconds'],unit='Elapsed (s)',key='scale-time')
        with tab2:chart(f,'input_rows',['peak_rss_mib'],unit='Peak memory (MiB)',key='scale-rss')
    with c2:
        st.subheader('AI validation outcomes'); af=pd.DataFrame([('Accepted',a['accepted']),('Rejected',a['rejected'])],columns=['Outcome','Replies']);bars(af,'Outcome','Replies',label='Replies',key='sys-ai',color='Outcome');st.caption('Real attempts and forced fallback fixtures are not pooled. Human semantic review is still pending.')
    with st.expander('Benchmark, scalability and validation details'):
        trials=rows.drop(columns=['stages','errors'],errors='ignore').rename(columns={'wall_seconds':'Total elapsed (s)','engine_seconds':'Deterministic workflow (s)'});table(trials);export(trials,'benchmark trials','benchmark-'+mode)
        table(pd.DataFrame([dict(metric=display_label(k),**v) for k,v in b['summary'][mode].items()])); f=f[['input_rows','processed_rows','wall_seconds','peak_rss_mib','rows_per_second','status']].rename(columns={'wall_seconds':'Total elapsed (s)','peak_rss_mib':'Peak RSS (MiB)'});table(f);export(f,'scalability','scale');st.json(a);st.caption('Fallback fixture: archived production run D.')
    with st.expander('Test evidence, costs and labor measurement'):
        st.code(tests.split('=============================== warnings')[0].strip());st.caption('No paid services required. Human time savings: PENDING_MEASUREMENT.')
