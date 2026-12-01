"""Build subscription flows and exact window operands from the modeled ledger."""
import numpy as np
import pandas as pd
from kpi_reconciliation import safe_join, compare

DIMS=['date','channel','source','campaign','country','subscription_plan']
FLOWS=['revenue','new_customers','new_subscriptions','renewals','cancellations']


def build(frame,dim,scenario,source,currency):
    if not frame.currency.eq(currency).all():
        raise ValueError('Mixed CRM currency')
    mapped=safe_join(frame,dim,'campaign_id',['channel']).rename(columns={'transaction_date':'date','campaign_id':'campaign'})
    mapped['source']=source
    mapped=mapped.assign(new_customers=mapped.transaction_type.eq('signup').astype(int),
                         renewals=mapped.transaction_type.eq('renewal').astype(int),
                         cancellations=mapped.transaction_type.eq('cancellation').astype(int))
    mapped['new_subscriptions']=mapped.new_customers
    fact=mapped.groupby(DIMS,as_index=False)[FLOWS].sum(min_count=1)
    checks=compare(scenario,source,'dimension join and daily flow aggregation',
                   {f:float(mapped[f].sum()) for f in FLOWS},{f:float(fact[f].sum()) for f in FLOWS})
    checks+=compare(scenario,source,'unique transaction positions',{'transactions':len(frame)},{'transactions':mapped.transaction_id.nunique()})
    return fact,mapped,checks


class Ledger:
    def __init__(self,frame,days,prices):
        self.days=days
        flow=frame.groupby('date')[FLOWS].sum().reindex(days,fill_value=0)
        plans=frame.subscription_plan.map(prices)
        if plans.isna().any():
            raise ValueError('Unknown plan in recurring revenue schedule')
        changes=((frame.new_customers-frame.cancellations)*plans).groupby(frame.date).sum()
        self.mrr=changes.reindex(days,fill_value=0).cumsum().to_numpy()
        self.stock=(flow.new_customers-flow.cancellations).cumsum().to_numpy()
        self.flow={f:np.r_[0,flow[f].cumsum().to_numpy()] for f in FLOWS}
        cancels=frame.loc[frame.cancellations.eq(1),['date','acquisition_date']]
        self.cancel_dates={i:np.sort(g.acquisition_date.to_numpy(dtype=str)) for i,g in cancels.groupby('date')}

    def window(self,a,b):
        metrics={f:float(v[b+1]-v[a]) for f,v in self.flow.items()}
        opening=int(self.stock[a-1]) if a else 0
        cohort=sum(int(np.searchsorted(self.cancel_dates[d],self.days[a])) for d in self.days[a:b+1] if d in self.cancel_dates)
        return dict(metrics,closing_active=int(self.stock[b]),closing_mrr=float(self.mrr[b]),opening_active=opening,
                    active_during_period=opening+metrics['new_customers'],opening_cohort_cancellations=cohort)
