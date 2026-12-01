"""Build strictly prior calendar windows and same-weekday references."""
from datetime import timedelta
import numpy as np


def history(days,index,values,window,min_n,weekday=False):
    today=days[index]
    left=today-timedelta(days=window)
    selected=[(d,v) for d,v in zip(days[max(0,index-window):index],values[max(0,index-window):index])
              if left<=d<today and np.isfinite(v) and (not weekday or d.weekday()==today.weekday())]
    if len(selected)<min_n:
        return None
    return np.array([v for _,v in selected],dtype=float),selected[0][0].isoformat(),selected[-1][0].isoformat()


def history_bundle(days,index,values,methods,business):
    lookup={}
    for name,spec in {**methods,'business':business}.items():
        key=(spec['window'],spec['min_n'],name=='same_weekday')
        if key not in lookup:
            lookup[key]=history(days,index,values,*key)
        yield name,lookup[key]
