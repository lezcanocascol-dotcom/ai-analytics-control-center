"""Equivalent calendar comparisons and trailing windows without look-ahead."""
import pandas as pd


def periods(days,frequency):
    sequence=pd.DatetimeIndex(days)
    code={'weekly':'W-SUN','monthly':'M'}[frequency]
    groups={}
    for i,period in enumerate(sequence.to_period(code)):
        groups.setdefault(period,[]).append(i)
    for p,idx in groups.items():
        start,end=str(p.start_time.date()),str(p.end_time.date())
        yield start,end,idx[0],idx[-1],days[idx[0]]==start and days[idx[-1]]==end


def comparisons(days,config):
    index={d:i for i,d in enumerate(days)}
    for i,day in enumerate(days):
        for name,lag in config['point_lags'].items():
            yield day,name,(i,i),(i-lag,i-lag),None
        if config['calendar_month_over_month']:
            date=pd.Timestamp(day)
            begin=date.replace(day=1)
            prev=begin-pd.DateOffset(months=1)
            aligned=prev+pd.Timedelta(days=date.day-1)
            bounds=(index.get(str(begin.date()),-1),i)
            prior=(index.get(str(prev.date()),-1),index.get(str(aligned.date()),-1) if aligned.month==prev.month else -1)
            yield day,'MOM_TO_DATE',bounds,prior,None
        for width in config['previous_windows']:
            yield day,f'PREVIOUS_{width}_DAYS',(i-width+1,i),(i-2*width+1,i-width),None
        for width in config['rolling_windows']:
            yield day,f'ROLLING_{width}_DAYS',(i-width+1,i),None,width


def change(current,previous):
    if current is None or previous is None:
        return None,None
    return current-previous, (current-previous)/previous if previous!=0 else None
