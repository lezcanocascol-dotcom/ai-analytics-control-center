"""Build daily, dimension-enriched paid platform operands."""
from kpi_reconciliation import safe_join, compare

SOURCES=('google_ads_daily','meta_ads_daily')
FIELDS=['impressions','clicks','spend','conversions','conversion_value']
DIMS=['date','channel','source','campaign','country','device']


def build(frame,dim,scenario,source,currency):
    if not frame.currency.eq(currency).all():
        raise ValueError(f'Mixed currency: {source}')
    before={f:float(frame[f].sum()) for f in FIELDS}
    mapped=safe_join(frame,dim,'campaign_id',['channel']).rename(columns={'campaign_id':'campaign'})
    mapped['source']=source
    fact=mapped.groupby(DIMS,as_index=False)[FIELDS].sum(min_count=1)
    checks=compare(scenario,source,'dimension join and daily grain',before,{f:float(fact[f].sum()) for f in FIELDS})
    return fact,checks
