"""Cardinality and operand conservation checks."""
import numpy as np
import pandas as pd


def safe_join(facts,dimension,field,attributes):
    result=facts.merge(dimension[[field,*attributes]],on=field,how='left',validate='many_to_one',indicator=True)
    if len(result)!=len(facts) or not result['_merge'].eq('both').all():
        raise ValueError(f'Unmatched or inflated dimension join: {field}')
    return result.drop(columns='_merge')


def compare(scenario,source,stage,before,after):
    rows=[]
    for key,value in before.items():
        result=after[key]
        ok=bool(np.isclose(value,result,rtol=0,atol=1e-6))
        rows.append(dict(scenario=scenario,source=source,check=stage,measure=key,before=value,after=result,passed=ok))
        if not ok:
            raise ValueError(f'Totals differ: {scenario}/{source}/{stage}/{key}: {value} vs {result}')
    return rows


def paid_join(ads,signup):
    key=['date','channel','campaign','country']
    joined=ads.merge(signup,on=key,how='outer',validate='one_to_one',indicator=True)
    # Observed absence of CRM signups on a known paid export slice is a real zero.
    joined['paid_new_customers']=joined.paid_new_customers.fillna(0)
    return joined
