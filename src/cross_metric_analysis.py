"""Identify corroborating movements without assigning causation."""
import numpy as np
from seasonal_baseline import history
from statistical_detectors import effect


def evidence(kpi,days,index,current,baseline,related,rules,settings):
    if baseline is None:
        return []
    primary,first,last=baseline
    expected=float(np.median(primary))
    _,delta=effect(current,expected)
    if delta is None:
        return []
    result=[]
    for r in rules:
        if r['kpi']!=kpi or r['paired'] not in related:
            continue
        helper=related[r['paired']]
        if not np.isfinite(helper[index]):
            continue
        past=history(days,index,helper,settings['window'],settings['min_n'])
        if past is None:
            continue
        paired_expected=float(np.median(past[0])); _,paired_delta=effect(helper[index],paired_expected)
        if paired_delta is None:
            continue
        qualifies=delta>=r['primary_change'] if r['direction']=='up' else delta<=-r['primary_change']
        joint=abs(paired_delta)<=r['paired_change'] if r['mode']=='stable' else paired_delta<=r['paired_change']
        if qualifies and joint:
            result.append(dict(method=r['id'],family='cross_metric',expected=expected,
                lower=expected*(1-r['primary_change']),upper=expected*(1+r['primary_change']),score=None,
                n=len(primary),first=first,last=last,direction=r['direction'],detail=r['evidence'],
                paired_kpi=r['paired'],paired_observed=float(helper[index]),paired_expected=paired_expected,
                paired_percentage_change=paired_delta))
    return result
