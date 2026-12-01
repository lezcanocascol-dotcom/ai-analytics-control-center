"""Apply magnitude and observed volume floors before a business alert."""
import numpy as np
from statistical_detectors import directional


def business_evidence(kpi,observed,volume,baseline,rules):
    if baseline is None:
        return []
    sample,first,last=baseline
    base=float(np.median(sample))
    if base<=0:
        return []
    result=[]
    for r in rules:
        if r['kpi']!=kpi or volume<r['min_volume']:
            continue
        delta=base*r['relative']
        direction=directional(observed,base,base-delta,base+delta,dict(direction=r['direction'],min_absolute=r['absolute'],min_relative=r['relative']))
        if direction:
            result.append(dict(method=r['id'],family='business',expected=base,lower=base-delta,upper=base+delta,
                score=None,n=len(sample),first=first,last=last,direction=direction,detail='Configured absolute, relative, and volume floors passed.'))
    return result
