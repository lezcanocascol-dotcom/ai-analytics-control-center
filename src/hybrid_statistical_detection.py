"""Prior-only robust forecasts; exactly one reference method is selected per KPI."""
import numpy as np


def estimate(method,history,offsets,noise):
    med=float(np.median(history)); values=history
    if method=='seasonal_mad':
        same=history[offsets%7==0]
        if len(same)>=3:med=float(np.median(same))
    elif method=='trend_mad':
        pairs={i:x for i,x in zip(offsets,history)}
        slopes=[(pairs[i-7]-x)/7 for i,x in pairs.items() if i-7 in pairs]
        if slopes:values=history+np.median(slopes)*offsets
        med=float(np.median(values))
    elif method=='ewma':
        med=float(np.average(history,weights=2**(-offsets/10)))
    if method=='percentile':return med,max(noise,float(np.quantile(np.abs(values-med),.87)))
    return med,max(noise,float(1.4826*np.median(np.abs(values-np.median(values)))))
