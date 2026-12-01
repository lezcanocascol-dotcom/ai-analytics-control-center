"""Deterministic checks against operational dimensions and source contracts."""
from itertools import product
import pandas as pd


def keys(frame, fields):
    return pd.MultiIndex.from_frame(frame[fields])


def row_rules(source, view, raw, refs, cfg, profile, emit):
    dim, calendar, mapping = (refs[x] for x in ('dim_campaign','dim_date','channel_mapping'))
    campaign_field = profile['campaign_field']
    campaign_key = 'campaign_name' if source=='ga4_daily' else 'campaign_id'
    lookup = dim.set_index(campaign_key)
    numeric_cols=[f for f,k in profile['types'].items() if k in ('integer','decimal')]
    for field in numeric_cols:
        minimum=cfg('DQ06')
        emit('DQ06',view[field].lt(minimum),field,raw[field],f'>= {minimum}')
    for field, kind in profile['types'].items():
        if kind=='date':
            emit('DQ08',view[field].notna() & ~view[field].isin(calendar.date),field,raw[field],'dim_date key')
    emit('DQ08',~view[campaign_field].isin(lookup.index) & view[campaign_field].ne(''),campaign_field,
         raw[campaign_field],'dim_campaign key')
    for field,domain in profile['categories'].items():
        emit('DQ09',view[field].ne('') & ~view[field].isin(domain),field,raw[field],domain)
    if 'currency' in view:
        emit('DQ07',view.currency.ne('') & ~view.currency.isin(cfg('DQ07')),'currency',raw.currency,cfg('DQ07'))
    if source=='ga4_daily':
        cols=['source','medium','channel']
        bad=~keys(view,cols).isin(keys(mapping,cols))
        for field in cols:
            bad |= view.campaign.isin(lookup.index) & view[field].ne(view.campaign.map(lookup[field]))
        emit('DQ10',bad,'source/medium/channel',raw[cols].agg('|'.join,axis=1),'canonical mapping and campaign UTM')
        for field in ('users','engaged_sessions'):
            emit('DQ11',view[field].gt(view.sessions),field,raw[field],'<= sessions')
    elif source!='crm_subscriptions':
        for lower,upper in [('clicks','impressions'),('conversions','clicks')]:
            emit('DQ12',view[lower].gt(view[upper]),lower,raw[lower],f'<= {upper}')
        known=view.campaign_id.isin(lookup.index)
        bad=view.campaign_name.ne(view.campaign_id.map(lookup.campaign_name)) | ~view.campaign_id.map(lookup.channel).isin(profile['channels'])
        emit('DQ13',known & bad,'campaign_id/campaign_name',raw.campaign_name,'campaign name and platform ownership')
        if source=='meta_ads_daily':
            ok=pd.Series(False,index=view.index)
            for suffix in cfg('DQ14'):
                ok |= view.adset_id.eq(view.campaign_id+'-'+suffix)
            emit('DQ14',~ok,'adset_id',raw.adset_id,'configured ad set of campaign')
    else:
        crm_rules(view,raw,lookup,cfg,emit)


def crm_rules(view,raw,lookup,cfg,emit):
    known=view.campaign_id.isin(lookup.index)
    emit('DQ15',known & view.acquisition_source.ne(view.campaign_id.map(lookup.channel)),
         'acquisition_source',raw.acquisition_source,'campaign acquisition channel')
    cancel=view.transaction_type.eq('cancellation')
    bad=~view.transaction_type.isin(['signup','renewal','cancellation']) | view.subscription_status.ne(cancel.map({True:'cancelled',False:'active'}))
    emit('DQ15',bad,'transaction_type/subscription_status',raw.subscription_status,'allowed lifecycle type and status')
    bad=cancel & view.revenue.ne(0) & view.revenue.notna()
    emit('DQ15',bad,'revenue',raw.revenue,'zero on cancellation')
    plans=cfg('plan_segments')
    emit('DQ15',~view.subscription_plan.isin(plans) | view.customer_segment.ne(view.subscription_plan.map(plans)),
         'subscription_plan/customer_segment',raw.customer_segment,'configured plan segment')
    eligible=view.transaction_date.notna() & view.acquisition_date.notna() & view.customer_id.ne('')
    ordered=view.loc[eligible].sort_values(['customer_id','transaction_date','transaction_id'])
    group=ordered.groupby('customer_id',sort=False)
    first=group.cumcount().eq(0)
    signup=ordered.transaction_type.eq('signup')
    delta=pd.to_datetime(ordered.transaction_date).groupby(ordered.customer_id).diff().dt.days
    prior_cancel=group.transaction_type.shift().eq('cancellation')
    bad=(first.ne(signup) | (signup & ordered.acquisition_date.ne(ordered.transaction_date)) |
         ordered.acquisition_date.gt(ordered.transaction_date) | (~first & delta.ne(cfg('DQ15')['billing_days'])) |
         prior_cancel)
    for field in ('acquisition_date','campaign_id','country','subscription_plan'):
        bad |= ordered[field].ne(group[field].transform('first'))
    emit('DQ15',bad.reindex(view.index,fill_value=False),'customer_lifecycle',raw.customer_id,
         'one signup, stable acquisition fields and plan, on-cycle renewals, terminal cancellation')


def coverage(source,view,refs,profile,cfg,active,op,aggregate):
    days=set(refs['dim_date'].date)
    field=profile['date']
    seen=set(view[field].dropna()) & days
    if active('DQ16'):
        op('DQ16','dates',len(days))
        for day in sorted(days-seen):
            aggregate('DQ16','AGGREGATE',day,field,'absent','expected calendar date',
                      'dates',{day},0,block=True)
    if active('DQ19'):
        op('DQ19','source',1)
        as_of=cfg('as_of_date') or max(days)
        last=max(seen) if seen else None
        if last is None or (pd.Timestamp(as_of)-pd.Timestamp(last)).days > cfg('DQ19'):
            aggregate('DQ19','SOURCE',as_of,field,last,f'within {cfg("DQ19")} days of {as_of}',
                      'source',{'freshness'},0)
    if not (active('DQ17') or active('DQ18')):
        return
    dim=refs['dim_campaign']
    categories=profile['categories']
    if source=='ga4_daily':
        cols=['campaign','country','device','landing_page']
        expected=set(product(dim.campaign_name,categories['country'],categories['device'],categories['landing_page']))
    else:
        dim=dim[dim.channel.isin(profile['channels'])]
        cols=['campaign_id','country','device']
        expected=set(product(dim.campaign_id,categories['country'],categories['device']))
        if source=='meta_ads_daily':
            cols.append('adset_id')
            expected={(*key,key[0]+'-'+suffix) for key in expected for suffix in cfg('DQ14')}
    if not expected:
        raise ValueError(f'No expected grain configured: {source}')
    for rule in ('DQ17','DQ18'):
        if active(rule):
            op(rule,'slots',len(expected)*len(days))
    groups={day:set(part[cols].itertuples(index=False,name=None)) for day,part in view.groupby(field)}
    for day in sorted(days):
        missing=expected-groups.get(day,set())
        if not missing:
            continue
        ratio=1-len(missing)/len(expected)
        faults={(day,*x) for x in missing}
        evidence={'present':len(expected)-len(missing),'expected':len(expected),'missing_keys':sorted(missing)}
        if ratio < cfg('DQ18') and active('DQ18'):
            aggregate('DQ18','AGGREGATE',day,'+'.join(cols),evidence,f'>= {cfg("DQ18")} daily coverage',
                      'slots',faults,0,block=True)
        elif active('DQ17'):
            aggregate('DQ17','AGGREGATE',day,'+'.join(cols),evidence,'complete expected grid','slots',faults,0)


def reconcile_crm(view,ga,refs,emit):
    dim=refs['dim_campaign'].set_index('campaign_id')
    signup=view.transaction_type.eq('signup')
    candidate=view.assign(campaign=view.campaign_id.map(dim.campaign_name),date=view.transaction_date)
    cols=['date','campaign','country']
    present=keys(candidate,cols).isin(keys(ga.drop_duplicates(cols),cols))
    emit('DQ20',signup & ~present,'transaction_date/campaign_id/country',view.campaign_id,
         'at least one structurally aligned GA4 slice; no metric parity required')
