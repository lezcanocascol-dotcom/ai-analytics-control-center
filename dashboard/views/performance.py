import pandas as pd
import streamlit as st
from dashboard.services import data
from dashboard.components.ui import choose,ranges,chart,table,export


def render(root,run):
    st.header('Marketing & Business Performance')
    st.caption('Paid platform conversion value is not CRM revenue. No unique-user or ratio aggregation is performed in the UI.')
    grain=st.radio('Grain',['KPI period','Channel / campaign trends','Native detail'],horizontal=True)
    if grain=='KPI period':
        period=st.radio('Reporting period',['Daily','Weekly'],horizontal=True,index=1 if run['reporting_mode']=='weekly' else 0)
        values=data.runfile(root,run,'kpis/fact_kpi_'+period.lower()+'.csv','csv')
        if values.empty:st.info('KPI file not available.');return
        scope=st.selectbox('Scope / source',sorted(values.scope.unique()),index=sorted(values.scope.unique()).index('ALL'))
        scoped=values.loc[values.scope.eq(scope)];ids=sorted(scoped.kpi_id.unique());kpi=st.selectbox('KPI',ids,index=ids.index('revenue') if 'revenue' in ids else 0)
        start,end=ranges(scoped,'period_end','p-date'); f=data.authorized_trend(values,kpi,scope,start,end)
        chart(f,'period_end',['value']);table(f);export(f,'KPI records','kpi-'+run['run_id'])
        spec=next((x for x in data.read(root,'config/kpi_definitions.json')['kpis'] if x['kpi_id']==kpi),{})
        st.caption(spec.get('business_limitations',''));st.caption('Reason and status are preserved in the scorecard.')
        return
    if grain=='Channel / campaign trends':
        st.caption('Scope-specific observations from the existing detector hierarchy; not calculated in the dashboard.')
        f=data.runfile(root,run,'detector/availability.csv','csv',('date','source','level','segment','kpi_id','observed','state','reason'))
        if f.empty:st.info('No hierarchical observations archived.');return
        level=st.radio('Hierarchy level',['channel','campaign'],horizontal=True);f=f.loc[f.level.eq(level)]
        if f.empty:st.info('No authorized observations at this level.');return
        for key in ('source','segment','kpi_id'):
            v=st.selectbox(key.title(),sorted(f[key].dropna().unique()),key=f'hierarchy-{key}');f=f.loc[f[key].eq(v)].copy()
        lo,hi=ranges(f,'date','hierarchy-date')
        if lo and hi:f=f.loc[f.date.between(str(lo),str(hi))]
        f.loc[f.state.isin(['DATA_QUALITY_BLOCKED','KPI_UNAVAILABLE']),'observed']=None
        chart(f,'date',['observed']);table(f);export(f,'hierarchy records','hierarchy-'+run['run_id']);return
    kind=st.selectbox('Detail family',['Marketing','Digital analytics','Business'])
    filename={'Marketing':'fact_marketing_daily.csv','Digital analytics':'fact_digital_analytics_daily.csv','Business':'fact_business_daily.csv'}[kind]
    f=data.runfile(root,run,'kpis/'+filename,'csv')
    if f.empty:st.info('No native detail exists for this run, or its source was blocked.');return
    for dimension in ('source','channel','campaign','country','device','landing_page','subscription_plan'):
        if dimension in f:
            val=choose(dimension.replace('_',' ').title(),f[dimension],'native-'+dimension);f=data.exact_slice(f,{dimension:val})
    lo,hi=ranges(f,'date','native-date')
    if lo and hi:f=f.loc[f.date.between(str(lo),str(hi))]
    public=['date','source','channel','campaign','country','device','landing_page','subscription_plan','coverage_status']
    for col in f.columns.difference(public):
        if pd.api.types.is_numeric_dtype(f[col]):f.loc[f.coverage_status.ne('COMPLETE'),col]=None
    available=[c for c in f.select_dtypes('number') if c not in public]
    if available:
        metric=st.selectbox('KPI / native operand',available);f=f[[c for c in public if c in f]+[metric]]
        if f.date.is_unique:chart(f,'date',[metric])
        else:st.caption('Choose an exact native slice for an unambiguous series. This table does not aggregate ratios.')
    table(f);export(f,'native records','native-'+run['run_id'])
