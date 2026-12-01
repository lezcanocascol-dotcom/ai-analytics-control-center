"""Strictly gated native-to-global monitoring series and compatible cross-source joins."""
import json
from itertools import chain
import numpy as np
import pandas as pd
from kpi_availability import authorize

ADS=('google_ads_daily','meta_ads_daily'); GA='ga4_daily'; CRM='crm_subscriptions'; BOTH=GA+'+'+CRM
FAMILIES={'marketing':(ADS, ['spend','conversions','clicks','impressions','conversion_value']),
          'digital':((GA,),['sessions','key_events']), 'business':((CRM,),['revenue','new_subscriptions'])}
FILES={'marketing':'fact_marketing_daily.csv','digital':'fact_digital_analytics_daily.csv','business':'fact_business_daily.csv'}


def build_series(path,meta):
    gate={x['source']:x for x in meta['quality_sources']}; gaps=meta['coverage_gaps']
    dates=sorted(pd.read_csv(path/'fact_kpi_daily.csv',usecols=['period_end']).period_end.unique())
    if list(pd.date_range(dates[0],dates[-1]).strftime('%Y-%m-%d'))!=dates:
        raise ValueError('Nonconsecutive KPI dates')
    frames={}
    for family,(sources,cols) in FAMILIES.items():
        frame=pd.read_csv(path/FILES[family]); frames[family]=frame
        if len(frame) and (not frame.run_id.eq(meta['run_id']).all() or not frame.quality_run_id.eq(meta['quality_run_id']).all() or
                         not frame.scenario.eq(meta['scenario']).all() or not all(authorize(gate.get(s,{})) for s in frame.source.unique())):
            raise ValueError('Unauthorized or mismatched native KPI data')
        scopes=[('+'.join(sources),sources,'global',[])]
        for s in sources:
            scopes.extend([(s,(s,),'source',[]),(s,(s,),'channel',['channel']),(s,(s,),'campaign',['campaign']),
                (s,(s,),'segment',['country'] if family=='business' else ['campaign','country','device'])])
        for source,required,level,fields in scopes:
            if level=='source' and len(sources)==1:
                continue  # identical to global at this family grain
            excluded=set(chain.from_iterable(gaps.get(s,[]) for s in required))
            auth=all(authorize(gate.get(s,{})) for s in required)
            if not auth or frame.empty:
                if level in ('source','global'):
                    yield family,source,level,'{}',dates,pd.DataFrame(index=dates,columns=cols,dtype=float),np.full(len(dates),not auth)
                continue
            part=frame.loc[frame.source.isin(required)]; coverage=np.array([d in excluded for d in dates])
            agg=part.groupby([*fields,'date'],as_index=False)[cols].sum(min_count=1)
            groups=[((),agg)] if not fields else agg.groupby(fields)
            for seg,f in groups:
                if not isinstance(seg,tuple):seg=(seg,)
                grid=f.set_index('date')[cols].reindex(dates); grid.loc[coverage]=np.nan
                yield family,source,level,json.dumps(dict(zip(fields,seg)),sort_keys=True),dates,grid,coverage
    cols=['key_events','new_subscriptions']
    if not all(authorize(gate.get(s,{})) for s in (GA,CRM)):
        yield 'aligned',BOTH,'segment','{}',dates,pd.DataFrame(index=dates,columns=cols,dtype=float),np.ones(len(dates),dtype=bool)
        return
    key=['date','campaign','country']
    events=frames['digital'].groupby(key,as_index=False).key_events.sum()
    signups=frames['business'].groupby(key,as_index=False).new_subscriptions.sum()
    aligned=events.merge(signups,on=key,how='inner',validate='one_to_one')
    coverage=np.array([d in set(gaps[GA])|set(gaps[CRM]) for d in dates])
    for (campaign,country),f in aligned.groupby(key[1:]):
        grid=f.set_index('date')[cols].reindex(dates);grid.loc[coverage]=np.nan
        yield 'aligned',BOTH,'segment',json.dumps({'campaign':campaign,'country':country},sort_keys=True),dates,grid,coverage
