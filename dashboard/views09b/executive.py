import pandas as pd
import streamlit as st
from dashboard.services import data
from dashboard.components09b.design import table,chart,kpi_card


def render(root,run):
    st.header('Executive Overview')
    report=data.runfile(root,run,'deliverables/report.json')
    if not report:st.warning('This run has no completed report.');return
    premium=st.session_state.get('_premium_ui',False)
    if not premium:st.caption('Historical synthetic reporting · Not live business results')
    score={r['kpi_id']:r for r in report['scorecard'] if r['scope']=='ALL'}
    definitions={r['kpi_id']:r for r in data.read(root,'config/kpi_definitions.json')['kpis']}
    ids=['revenue','spend','conversions','sessions','cpa','platform_roas','new_subscriptions','cancellations']
    for i,cols in enumerate((st.columns(4),st.columns(4))):
        for c,k in zip(cols,ids[4*i:4*i+4]):kpi_card(c,score.get(k,{}),definitions.get(k,{'kpi_id':k}))
    fact=data.runfile(root,run,'kpis/fact_kpi_daily.csv','csv',('kpi_id','scope','period_end','status','value'))
    with st.container():
        left,right=st.columns(2)
        with left:
            st.subheader('Revenue trend · daily CRM');chart(data.authorized_trend(fact,'revenue','ALL',end=run['analysis_date']),'period_end',['value'],unit='Revenue (EUR)',key='ov-revenue')
        with right:
            st.subheader('Advertising performance · daily')
            options=['ALL',*sorted(s for s in fact.scope.dropna().unique() if s.endswith('_ads_daily'))] if not fact.empty else ['ALL']
            if premium:
                with st.expander('Advertising scope'):scope=st.selectbox('Source scope',options,key='ov-paid')
            else:scope=st.selectbox('Advertising scope',options,key='ov-paid')
            chart(data.authorized_trend(fact,'spend',scope,end=run['analysis_date']),'period_end',['value'],unit='Spend (EUR)',key='ov-spend')
    left,right=st.columns(2)
    with left:
        st.subheader('Subscription performance · daily')
        k=st.selectbox('Subscription metric',['new_subscriptions','renewals','cancellations'],format_func=lambda x:definitions.get(x,{}).get('kpi_name',x))
        chart(data.authorized_trend(fact,k,'ALL',end=run['analysis_date']),'period_end',['value'],unit='Subscriptions (count)',key='ov-subscriptions')
    with right:
        with st.container(border=True):
            st.subheader('Source availability');st.caption(report['executive_summary'])
            table(pd.DataFrame([{'Source':k,'Gate':v.replace('_',' ').title()} for k,v in run['source_availability'].items()]))
    left,right=st.columns([1.2,1])
    with left:
        st.subheader('Priority incidents');st.caption('Prioritized detector episodes are not human-confirmed problems.')
        p=pd.DataFrame(report['priority']);table(p[[k for k in ('kpi_id','source','severity','date','queue_reason') if k in p]],12)
    with right:
        with st.container(border=True):
            st.subheader('Validated briefing');ai,_=data.accepted_ai(root,run)
            if ai:st.caption('This run · Automatically validated · Human review required');st.write(ai['executive_summary'])
            else:
                st.info('No automatically validated briefing attached to this run.')
                archive,_,_=data.phase06_ai(root,run['scenario'])
                if archive:
                    with st.expander('Separate archived briefing · '+archive['analysis_date']):st.caption('Different analysis ID; not merged with this run.');st.write(archive['executive_summary'])
