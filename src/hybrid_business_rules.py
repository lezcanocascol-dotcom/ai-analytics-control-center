"""Independent business direction and paired-operand checks."""
import numpy as np


def corroboration(kpi,columns,i,prior):
    partner={'spend':'conversions','sessions':'key_events'}.get(kpi)
    if not partner:return True,''
    a=columns[partner]; h=a[prior]; h=h[np.isfinite(h)]
    if len(h)<5 or not np.isfinite(a[i]):return False,'paired operand missing'
    expected=np.median(h)
    # Compare against a recent reference, not the current KPI's statistical band.
    return a[i]-expected<=max(1.,.20*expected),f'{partner}: {a[i]:.3g} vs prior median {expected:.3g}'


def rule(kpi,difference,relative,impact,profile,variant,paired):
    material=profile['relative']*variant['material']
    eligible=relative>=material and difference>=profile['absolute']*variant['material'] and impact>=profile['impact']*variant['material']
    return eligible and paired, eligible and paired and relative>=material*variant['strong'] and impact>=profile['impact']*variant['strong']
