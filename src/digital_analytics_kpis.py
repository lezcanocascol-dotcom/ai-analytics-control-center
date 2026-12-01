"""Retain GA4 user counts only at their original daily slice."""
from kpi_reconciliation import safe_join, compare

FIELDS=['users','sessions','engaged_sessions','key_events']
DIMS=['date','channel','source','campaign','country','device','landing_page','utm_source','medium']


def build(frame,dim,scenario,source):
    mapped=frame.rename(columns={'campaign':'campaign_name','source':'utm_source'})
    mapped=safe_join(mapped,dim,'campaign_name',['campaign_id']).rename(columns={'campaign_id':'campaign'})
    mapped['source']=source
    if mapped.duplicated(DIMS).any():
        raise ValueError('GA4 slice grain is not unique')
    fact=mapped[DIMS+FIELDS].sort_values(DIMS)
    checks=compare(scenario,source,'dimension join; users check is not a KPI',
                   {f:float(frame[f].sum()) for f in FIELDS},{f:float(fact[f].sum()) for f in FIELDS})
    return fact,checks
