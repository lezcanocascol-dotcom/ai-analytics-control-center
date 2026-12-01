import pandas as pd
import streamlit as st
from dashboard.services import data
from dashboard.components.ui import fmt,table,chart


def render(root,run):
    st.header('Executive Overview')
    report=data.runfile(root,run,'deliverables/report.json')
    if not report:st.warning('This run has no completed report.');return
    st.caption(report['executive_summary'])
    score={r['kpi_id']:r for r in report['scorecard'] if r['scope']=='ALL'}
    ids=['revenue','spend','conversions','sessions','cpa','platform_roas','new_subscriptions','cancellations']
    for i,cols in enumerate((st.columns(4),st.columns(4))):
        for c,k in zip(cols,ids[4*i:4*i+4]):
            v=score.get(k,{});blocked=v.get('status')!='AVAILABLE';c.metric(k.replace('_',' ').title(),fmt(v.get('current_value') if not blocked else None,v.get('unit')),delta=None if blocked or v.get('absolute_change') is None else fmt(v['absolute_change'],v.get('unit')))
            if blocked:c.caption(v.get('reason') or 'Unavailable at this reporting scope.')
    st.subheader('Revenue evolution · daily CRM measure')
    facts=data.runfile(root,run,'kpis/fact_kpi_daily.csv','csv',('kpi_id','scope','period_end','status','value'))
    f=data.authorized_trend(facts,'revenue','ALL',end=run['analysis_date']);chart(f,'period_end',['value'])
    st.subheader('Quality Gate and priority queue')
    table(pd.DataFrame([{'Source':k,'Gate':v} for k,v in run['source_availability'].items()]))
    table(pd.DataFrame(report['priority']),12)
    st.caption('Execution: '+str(run['completed_at'])+' | '+run['run_id'])
    ai,_=data.accepted_ai(root,run)
    if ai:st.info('Automatically validated AI draft · human review required');st.write(ai['executive_summary'])
    else:
        historical,_,_=data.phase06_ai(root,run['scenario'])
        if historical:st.caption(f"Latest archived validated scenario briefing: {historical['analysis_date']} (different analysis ID; not merged with this run).") ;st.write(historical['executive_summary'])
        else:st.info('No validated AI briefing for this run.')
