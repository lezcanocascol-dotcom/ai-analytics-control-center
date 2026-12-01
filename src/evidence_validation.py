"""Exposure and evidence validation without suppressing the signal journal."""
import numpy as np


def volume(kpi,columns,i,prior,config):
    floors={'cpa':[('conversions','min_conversions_for_cpa'),('spend','min_spend')],
      'cpc':[('clicks','min_clicks')],'platform_roas':[('spend','min_spend')],'ctr':[('impressions','min_impressions')],
      'spend':[('clicks','min_clicks')],'conversions':[('clicks','min_clicks')],
      'sessions':[('sessions','min_sessions')],'ga4_events_per_signup':[('new_subscriptions','min_signups')],
      'revenue':[('revenue','min_revenue')]}
    ratios=[]
    for f,floor in floors[kpi]:
        observed=columns[f][i]
        if kpi=='revenue':observed=np.fmax(observed,np.nanmedian(columns[f][prior]))
        ratios.append(observed/config[floor])
    margin=float(min(ratios))
    return np.isfinite(margin) and margin>=1,margin if np.isfinite(margin) else 0.


def validate(statistical,business,strong,persistent,adequate_volume,relative):
    if not adequate_volume:return False,'insufficient observed exposure; retain signals'
    if strong:return True,'independent strong business rule'
    if statistical and business:return True,'statistical and business evidence agree'
    if persistent and relative:return True,'persistent directional change'
    return False,'retained for monitoring; no promotion evidence'
