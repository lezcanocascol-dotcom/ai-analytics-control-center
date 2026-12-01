"""Aggregate each source to compatible acquisition keys before reconciliation."""
import json
from itertools import product
import pandas as pd
from kpi_availability import authorize

GA='ga4_daily'; CRM='crm_subscriptions'; ADS=('google_ads_daily','meta_ads_daily')


def relations(frames,gate,gaps,days,dim,countries):
    key=['date','campaign','country']
    definitions=[('ga4_events_per_signup',GA,'key_events','new_subscriptions')]
    definitions.extend((kid,s,n,d) for s in ADS for kid,n,d in (
        ('platform_conversions_per_signup','conversions','new_subscriptions'),('revenue_per_paid_eur','revenue','spend')))
    for kid,source,n,d in definitions:
        label=f'{source}+{CRM}'
        missing=[s for s in (source,CRM) if not authorize(gate.get(s,{}))]
        if missing:
            yield kid,label,'{}',pd.DataFrame({'date':days,'status':'DATA_QUALITY_BLOCKED','reason':'Sources not authorized: '+', '.join(missing)})
            continue
        f=frames['digital'] if source==GA else frames['marketing'].loc[lambda f:f.source.eq(source)]
        crm=frames['business']
        a=(d if kid=='revenue_per_paid_eur' else n)
        b=(n if kid=='revenue_per_paid_eur' else d)
        platform=f.groupby(key,as_index=False)[a].sum(min_count=1)
        flows=crm.groupby(key,as_index=False)[b].sum(min_count=1)
        joined=platform.merge(flows,on=key,how='left',validate='one_to_one')
        excluded=set(gaps.get(source,[]))|set(gaps.get(CRM,[]))
        for (campaign,country),group in joined.groupby(['campaign','country']):
            series=group.set_index('date').reindex(days).rename_axis('date').reset_index()
            series['status']='AVAILABLE'
            series['reason']=''
            bad=series.date.isin(excluded)|series[[n,d]].isna().any(axis=1)|series[d].le(0)
            series.loc[bad,'status']='KPI_UNAVAILABLE'
            series.loc[bad,'reason']='Missing aligned operand, documented coverage gap, or zero denominator'
            series['value']=(series[n]/series[d]).where(~bad)
            series['volume']=series[d]
            yield kid,label,json.dumps({'campaign':campaign,'country':country},sort_keys=True),series
