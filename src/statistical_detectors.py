"""Single-observation tests against strictly prior reference observations."""
import numpy as np
from scipy.stats import median_abs_deviation


def band(method,observed,x,spec):
    median=float(np.median(x)); mean=float(np.mean(x))
    if method in {'z_score','rolling_std','modified_z'}:
        base=median if method!='z_score' else mean
        spread=float(median_abs_deviation(x,scale='normal')) if method=='modified_z' else float(np.std(x,ddof=1))
        if not np.isfinite(spread) or spread<=0:
            return None
        delta=spec['limit']*spread
        return base,base-delta,base+delta,(observed-base)/spread
    if method=='iqr':
        q1,q3=np.quantile(x,[.25,.75]); diff=q3-q1
        if diff<=0:
            return None
        return median,q1-spec['limit']*diff,q3+spec['limit']*diff,(observed-median)/diff
    if method=='percentile':
        lower,upper=np.quantile(x,[spec['lower'],spec['upper']]); width=upper-lower
        if width<=0:
            return None
        return median,lower-width*spec['padding'],upper+width*spec['padding'],None
    if method in {'rolling_mean','rolling_median','percentage_change','same_weekday'}:
        base=mean if method=='rolling_mean' else float(x[-1]) if method=='percentage_change' else median
        if base<=0:
            return None
        frac=(observed-base)/base
        return base,base*(1-spec['limit']),base*(1+spec['limit']),frac
    raise ValueError(f'Unsupported method: {method}')


def effect(observed,expected):
    absolute=observed-expected
    return absolute,absolute/abs(expected) if expected!=0 else None


def directional(observed,expected,lower,upper,profile):
    delta,pct=effect(observed,expected)
    if pct is None or abs(delta)<profile['min_absolute'] or abs(pct)<profile['min_relative']:
        return None
    if observed<lower and profile['direction'] in ('down','both'):
        return 'down'
    if observed>upper and profile['direction'] in ('up','both'):
        return 'up'
    return None
