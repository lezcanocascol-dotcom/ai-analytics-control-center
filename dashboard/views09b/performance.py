import pandas as pd
import streamlit as st
from dashboard.services import data
from dashboard.components09b.design import choose,ranges,chart,table,export,kpi_card


def render(root,run):
    st.header('Marketing & Business Performance')
    st.caption('Paid platform conversion value is not CRM revenue. No unique-user or ratio aggregation is performed in the UI.')
    grain=st.radio('Grain',['KPI period','Channel / campaign trends','Native detail'],horizontal=True)
    definitions={r['kpi_id']:r for r in data.read(root,'config/kpi_definitions.json')['kpis']}
    if grain=='KPI period':
        period=st.radio('Reporting period',['Daily','Weekly'],horizontal=True,index=1 if run['reporting_mode']=='weekly' else 0)
        values=data.runfile(root,run,'kpis/fact_kpi_'+period.lower()+'.csv','csv')
        if values.empty:st.info('KPI file not available.');return
        controls=st.columns([1,1,1.3]);scope=controls[0].selectbox('Scope / source',sorted(values.scope.unique()),index=sorted(values.scope.unique()).index('ALL'))
        scoped=values.loc[values.scope.eq(scope)];ids=sorted(scoped.kpi_id.unique());kpi=controls[1].selectbox('KPI',ids,index=ids.index('revenue') if 'revenue' in ids else 0,format_func=lambda x:definitions.get(x,{}).get('kpi_name',x))
        with controls[2]:start,end=ranges(scoped,'period_end','p-date')
        f=data.authorized_trend(values,kpi,scope,start,end);spec=definitions.get(kpi,{})
        st.subheader(spec.get('kpi_name',kpi)+' trend')
        chart(f,'period_end',['value'],unit=spec.get('unit',''),key='performance-main')
        report=data.runfile(root,run,'scorecard.json') or []
        if period.lower()==run['reporting_mode'] and end and str(end)==run['analysis_date']:
            cards=[r for r in report if r['scope']==scope and r['kpi_id'] in ('revenue','spend','conversions','cpa','platform_roas','new_subscriptions') and r['kpi_id'] in ids]
            for start_i in (0,3):
                if cards[start_i:start_i+3]:
                    for c,r in zip(st.columns(3),cards[start_i:start_i+3]):kpi_card(c,r,definitions[r['kpi_id']])
        with st.expander('KPI table and filtered export',expanded=True):table(f);export(f,'KPI records','kpi-'+run['run_id'])
        spec=next((x for x in data.read(root,'config/kpi_definitions.json')['kpis'] if x['kpi_id']==kpi),{})
        st.caption(spec.get('business_limitations',''));st.caption('Reason and status are preserved in the scorecard.')
        return
    if grain=='Channel / campaign trends':
        st.caption('Scope-specific observations from the existing detector hierarchy; not calculated in the dashboard.')
        f=data.runfile(root,run,'detector/availability.csv','csv',('date','source','level','segment','kpi_id','observed','state','reason'))
        if f.empty:st.info('No hierarchical observations archived.');return
        level=st.radio('Hierarchy level',['channel','campaign'],horizontal=True);f=f.loc[f.level.eq(level)]
        if f.empty:st.info('No authorized observations at this level.');return
        for c,key in zip(st.columns(3),('source','segment','kpi_id')):
            v=c.selectbox(key.title(),sorted(f[key].dropna().unique()),key=f'hierarchy-{key}');f=f.loc[f[key].eq(v)].copy()
        lo,hi=ranges(f,'date','hierarchy-date')
        if lo and hi:f=f.loc[f.date.between(str(lo),str(hi))]
        f.loc[f.state.isin(['DATA_QUALITY_BLOCKED','KPI_UNAVAILABLE']),'observed']=None
        chart(f,'date',['observed']);table(f);export(f,'hierarchy records','hierarchy-'+run['run_id']);return
    kind=st.selectbox('Detail family',['Marketing','Digital analytics','Business'])
    filename={'Marketing':'fact_marketing_daily.csv','Digital analytics':'fact_digital_analytics_daily.csv','Business':'fact_business_daily.csv'}[kind]
    f=data.runfile(root,run,'kpis/'+filename,'csv')
    if f.empty:st.info('No native detail exists for this run, or its source was blocked.');return
    with st.expander('Advanced detail filters'):
        ds=[d for d in ('source','channel','campaign','country','device','landing_page','subscription_plan') if d in f]
        for offset in range(0,len(ds),4):
            for col,dimension in zip(st.columns(4),ds[offset:offset+4]):
                with col:val=choose(dimension.replace('_',' ').title(),f[dimension],'native-'+dimension)
                f=data.exact_slice(f,{dimension:val})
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
