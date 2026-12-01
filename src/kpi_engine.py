"""Run independent production and clean-baseline KPI evaluations."""
import argparse
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

import business_kpis as business
import digital_analytics_kpis as digital
import marketing_kpis as marketing
from data_quality_engine import ROOT, run as quality_run, sha as hash_file
from kpi_availability import authorize, blockers, compute
from kpi_reconciliation import compare, paid_join
from time_intelligence import change, comparisons, periods

GA='ga4_daily'; CRM='crm_subscriptions'; GOOGLE,META=marketing.SOURCES
DOMAINS={'marketing':'fact_marketing_daily','digital':'fact_digital_analytics_daily','business':'fact_business_daily'}


def read_json(path):
    return json.loads(path.read_text())


def canonical(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()


def save(frame,path):
    path.parent.mkdir(parents=True,exist_ok=True)
    frame.to_csv(path,index=False,lineterminator='\n',float_format='%.10f')


def quality_inputs(root,scenario):
    clean=scenario=='baseline'
    manifest,issues,_,_,out=quality_run(root,input_dir=root/'data'/('clean' if clean else 'raw'),write=False)
    if not clean:
        previous=read_json(root/'logs/data_quality_run.json')
        for key in ('run_id','raw_sha256','contract_sha256','sources'):
            if manifest[key]!=previous[key]:
                raise ValueError(f'Phase 03 authorization is stale: {key}')
    gate={x['source']:dict(x) for x in manifest['sources']}
    for source,entry in gate.items():
        entry['reason']='; '.join(sorted({i['rule_id'] for i in issues if i['source']==source and i['severity'] in ('CRITICAL','WARNING')}))
    data={}
    for source,entry in gate.items():
        if not authorize(entry):
            continue
        candidate=out[source][0].reset_index(drop=True).astype('string')
        if not clean:
            approved=pd.read_csv(root/'data/processed/validated'/f'{source}.csv',dtype='string',keep_default_na=False)
            pd.testing.assert_frame_equal(candidate,approved)
            candidate=approved
        for f in set(candidate.columns)&set(marketing.FIELDS+digital.FIELDS+['revenue']):
            candidate[f]=pd.to_numeric(candidate[f],errors='raise')
        data[source]=candidate
    incomplete={s:{i['affected_date'] for i in issues if i['source']==s and i['rule_id'] in {'DQ16','DQ17','DQ18'}} for s in gate}
    return manifest,gate,data,incomplete


def add_operands(fact, days, fields):
    grouped=fact.groupby('date')[fields].sum(min_count=1).reindex(days)
    return grouped


def sum_quality_window(frame,field,a,b):
    series=frame[field].iloc[a:b+1]
    return None if series.isna().any() else float(series.sum())


def build_scenario(root,scenario,output):
    cfg=read_json(root/'config/kpi_definitions.json')
    model=read_json(root/'config/data_generation_config.json')
    specs=cfg['kpis']
    manifest,gate,data,incomplete=quality_inputs(root,scenario)
    dim=pd.read_csv(root/'data/reference/dim_campaign.csv',dtype=str)
    days=sorted(pd.read_csv(root/'data/reference/dim_date.csv',dtype=str).date.tolist())
    if pd.date_range(days[0],days[-1]).strftime('%Y-%m-%d').tolist()!=days:
        raise ValueError('The KPI calendar must be consecutive')
    source_keys=sorted(gate)
    provenance=dict(scenario=scenario,run_id=canonical([scenario,manifest['run_id'],hash_file(root/'config/kpi_definitions.json'),
        {p.name:hash_file(p) for p in (root/'src').glob('*.py') if p.stem.startswith(('kpi_','time_intelligence','marketing_kpis','digital_analytics_kpis','business_kpis'))}])[:20],quality_run_id=manifest['run_id'])
    facts={}; checks=[]; per_source={}; ledger=None; mapped=None
    for source in source_keys:
        if source not in data:
            continue
        frame=data[source]
        if source in marketing.SOURCES:
            fact,recs=marketing.build(frame,dim,scenario,source,cfg['currency'])
            per_source[source]=fact
        elif source==GA:
            fact,recs=digital.build(frame,dim,scenario,source)
            facts['digital']=fact
        else:
            fact,mapped,recs=business.build(frame,dim,scenario,source,cfg['currency'])
            facts['business']=fact
            ledger=business.Ledger(mapped,days,model['plan_prices'])
        checks.extend(recs)
    marketing_fact=pd.concat(list(per_source.values()),ignore_index=True) if per_source else pd.DataFrame(columns=marketing.DIMS+marketing.FIELDS)
    facts['marketing']=marketing_fact
    daily_ads={s:add_operands(f,days,marketing.FIELDS) for s,f in per_source.items()}
    daily_ga=add_operands(facts['digital'],days,digital.FIELDS[1:]) if GA in data else None
    route=read_json(root/'config/data_quality_rules.json')['source_settings']
    paid={}; aligned=[]
    for source,fact in per_source.items():
        if mapped is None:
            break
        keys=['date','channel','campaign','country']
        ad=fact.groupby(keys,as_index=False).spend.sum().rename(columns={'spend':'paid_spend'})
        eu=mapped.loc[mapped.channel.isin(route[source]['channels'])].groupby(keys,as_index=False).new_customers.sum()
        signup=eu.loc[eu.new_customers.gt(0)].rename(columns={'new_customers':'paid_new_customers'})
        joined=paid_join(ad,signup)
        checks+=compare(scenario,source,'paid join: spend and signup conservation',
                        {'paid_spend':ad.paid_spend.sum(),'paid_new_customers':signup.paid_new_customers.sum()},
                        {'paid_spend':joined.paid_spend.sum(),'paid_new_customers':joined.paid_new_customers.sum()})
        paid[source]=add_operands(joined,days,['paid_spend','paid_new_customers'])
        joined['source']=source
        joined['status']=np.where(joined.paid_spend.isna(),'NULL_INPUT',np.where(joined.date.isin(incomplete[source]),'INCOMPLETE_PERIOD',
                            np.where(joined.paid_new_customers.eq(0),'ZERO_DENOMINATOR','AVAILABLE')))
        joined['value']=(joined.paid_spend/joined.paid_new_customers).where(joined.status.eq('AVAILABLE'))
        aligned.append(joined.drop(columns='_merge'))
    @lru_cache(maxsize=None)
    def evaluate(kid,a,b,scope='ALL',full=True):
        k=spec_by[kid]
        domain=k['domain']; num=k['numerator']; den=k['denominator']
        required=k['required_sources']
        if scope!='ALL' and (domain=='marketing' or kid=='cac'):
            required=[scope]+([CRM] if kid=='cac' else [])
        block=blockers(required,gate)
        if k['availability_status']=='UNAVAILABLE':
            block='; '.join(filter(None,[block,k['business_limitations']]))
        if block:
            return None,None,*compute(None,blocked=block)
        if k['aggregation_method']=='exact_slice_only':
            return None,None,None,'NOT_APPLICABLE',k['business_limitations']
        if a<0 or b<0 or b>=len(days) or a>b or not full:
            return None,None,None,'INCOMPLETE_PERIOD','insufficient complete calendar history'
        if any(set(days[a:b+1]) & incomplete[s] for s in required):
            return None,None,None,'INCOMPLETE_PERIOD','source has a documented coverage gap in this window'
        def totals(frames,field):
            if field is None:
                return None
            values=[sum_quality_window(f,field,a,b) for f in frames]
            return None if any(v is None for v in values) else sum(values)
        if domain=='marketing' or kid=='cac':
            collection=paid if kid=='cac' else daily_ads
            platforms=marketing.SOURCES if scope=='ALL' else (scope,)
            frames=[collection[s] for s in platforms]
            n,d=totals(frames,num),totals(frames,den)
        elif domain=='digital':
            n,d=totals([daily_ga],num),totals([daily_ga],den)
        else:
            values=business_window(a,b)
            n,d=values.get(num),values.get(den)
        return n,d,*compute(n,d,has_denominator=den is not None,scale=k['scale'])
    spec_by={k['kpi_id']:k for k in specs}
    business_window=lru_cache(maxsize=None)(ledger.window) if ledger else None
    pairs=[(k['kpi_id'],scope) for k in specs for scope in
           (('ALL',*marketing.SOURCES) if k['domain']=='marketing' or k['kpi_id']=='cac' else ('ALL',))]
    def row(kid,scope,start,end,a,b,full=True):
        n,d,value,status,reason=evaluate(kid,a,b,scope,full)
        return dict(**provenance,kpi_id=kid,scope=scope,period_start=start,period_end=end,numerator=n,denominator=d,
                    value=value,status=status,reason=reason,unit=spec_by[kid]['unit'],
                    period_completeness=('NOT_EVALUATED' if status in ('UNAVAILABLE','NOT_APPLICABLE') else
                                          'INCOMPLETE' if status=='INCOMPLETE_PERIOD' else 'COMPLETE'))
    periodic={'daily':pd.DataFrame([row(k,s,d,d,i,i) for i,d in enumerate(days) for k,s in pairs])}
    for period in ('weekly','monthly'):
        periodic[period]=pd.DataFrame([row(k,s,start,end,a,b,full) for start,end,a,b,full in periods(days,period) for k,s in pairs])
    summary=pd.DataFrame([row(k,s,days[0],days[-1],0,len(days)-1) for k,s in pairs])
    temporal=[]
    for day,kind,current,prev,width in comparisons(days,cfg['comparisons']):
        for kid,scope in pairs:
            n,d,v,status,reason=evaluate(kid,*current,scope)
            previous=evaluate(kid,*prev,scope) if prev is not None else (None,None,None,'NOT_APPLICABLE','')
            absolute,relative=change(v,previous[2]); rolling=None
            if width and status=='AVAILABLE':
                vals=[evaluate(kid,i,i,scope)[2] for i in range(current[0],current[1]+1)]
                if spec_by[kid]['denominator'] is not None:
                    rolling=v  # A window ratio is recomputed from its operands, never averaged.
                elif all(value is not None for value in vals):
                    rolling=float(np.mean(vals))
            temporal.append(dict(**provenance,date=day,comparison=kind,kpi_id=kid,scope=scope,current_value=v,
                previous_value=previous[2],absolute_change=absolute,percentage_change=relative,rolling_average=rolling,
                current_status=status,previous_status=previous[3],period_completeness='INCOMPLETE' if 'INCOMPLETE_PERIOD' in (status,previous[3]) else
                'NOT_EVALUATED' if status in ('UNAVAILABLE','NOT_APPLICABLE') else 'COMPLETE',reason=reason or previous[4]))
    temporal=pd.DataFrame(temporal)
    # Native-grain dimension facts keep observed partial operands visible and explicitly labeled.
    for domain,filename in DOMAINS.items():
        frame=facts.get(domain,pd.DataFrame(columns=(digital.DIMS+digital.FIELDS if domain=='digital' else business.DIMS+business.FLOWS)))
        if len(frame):
            frame=frame.copy(); needs=['source','date']
            frame['coverage_status']=['INCOMPLETE_PERIOD' if day in incomplete[s] else 'COMPLETE' for s,day in frame[needs].itertuples(index=False,name=None)]
            if domain in ('digital','marketing'):
                for k in specs:
                    if k['domain']==domain and k['denominator'] and k['numerator'] in frame:
                        den=frame[k['denominator']]
                        frame[k['kpi_id']]=(frame[k['numerator']]/den*k['scale']).where(den.ne(0)&frame.coverage_status.eq('COMPLETE'))
            elif domain=='business':
                # Daily stocks by acquisition slice, with explicitly observed zero transaction days.
                groups=business.DIMS[1:]
                by=frame[groups].drop_duplicates().assign(_j=1).merge(pd.DataFrame({'date':days,'_j':1}),on='_j').drop(columns='_j')
                frame=by.merge(frame,on=business.DIMS,how='left',validate='one_to_one').sort_values(business.DIMS)
                frame[business.FLOWS]=frame[business.FLOWS].fillna(0)
                prices=frame.subscription_plan.map(model['plan_prices'])
                frame['active_subscribers']=(frame.new_customers-frame.cancellations).groupby([frame[f] for f in groups]).cumsum()
                frame['mrr']=frame.active_subscribers*prices
                frame['opening_active']=frame.active_subscribers-frame.new_customers+frame.cancellations
                frame['active_during_day']=frame.opening_active+frame.new_customers
                cohort=mapped.loc[mapped.cancellations.eq(1)&mapped.acquisition_date.lt(mapped.date)].groupby(business.DIMS).size().rename('opening_cohort_cancellations')
                frame=frame.join(cohort,on=business.DIMS,validate='one_to_one')
                frame['opening_cohort_cancellations']=frame.opening_cohort_cancellations.fillna(0)
                frame['arpu']=(frame.revenue/frame.active_during_day).where(frame.active_during_day.ne(0))
                frame['churn_rate']=(frame.opening_cohort_cancellations/frame.opening_active).where(frame.opening_active.ne(0))
                checks+=compare(scenario,CRM,'segment stock and MRR reconciliation',
                       {'active_subscribers':ledger.stock[-1],'mrr':ledger.mrr[-1]},
                       {f:frame.loc[frame.date.eq(days[-1]),f].sum() for f in ('active_subscribers','mrr')})
                frame['coverage_status']=np.where(frame.date.isin(incomplete[CRM]),'INCOMPLETE_PERIOD','COMPLETE')
        save(frame.assign(**provenance),output/f'{filename}.csv')
    if aligned:
        save(pd.concat(aligned,ignore_index=True).assign(**provenance),output/'fact_paid_cac_daily.csv')
    for p,frame in periodic.items():
        save(frame,output/f'fact_kpi_{p}.csv')
    save(temporal,output/'fact_kpi_comparisons.csv')
    availability=[]
    for kid,scope in pairs:
        sample=periodic['daily'].loc[lambda f:f.kpi_id.eq(kid)&f.scope.eq(scope)]
        overall=summary.loc[lambda f:f.kpi_id.eq(kid)&f.scope.eq(scope)].iloc[0]
        native_count=len(facts['digital']) if kid=='users' and scope=='ALL' and GA in data else 0
        availability.append(dict(**provenance,kpi_id=kid,scope=scope,availability_status='SLICE_ONLY' if native_count else
            'AVAILABLE' if sample.status.eq('AVAILABLE').any() else overall.status,available_daily_values=int(sample.status.eq('AVAILABLE').sum()),
            available_native_values=native_count,period_status=overall.status,reason=overall.reason))
    availability=pd.DataFrame(availability)
    save(availability,output/'kpi_availability.csv')
    save(summary,output/'fact_kpi_period_summary.csv')
    run_info=dict(**provenance,quality_sources=list(gate.values()),input_sha256=manifest['raw_sha256'],
        rows_processed={s:len(data[s]) if s in data else 0 for s in gate},coverage_gaps={s:sorted(v) for s,v in incomplete.items()},
        defined_kpis=len(specs),calculated_unique_kpis=int(availability.loc[availability.availability_status.isin(['AVAILABLE','SLICE_ONLY']),'kpi_id'].nunique()),
        full_period_available_kpis=int(summary.loc[summary.status.eq('AVAILABLE'),'kpi_id'].nunique()),
        grain_rows={p:len(f) for p,f in periodic.items()},reconciliation_checks=len(checks))
    return run_info, checks, summary, periodic['daily'], temporal, availability


def run(root=ROOT,scenarios=('production','baseline'),destination=None):
    clock=perf_counter(); root=Path(root); dest=Path(destination or root)
    records=[]; all_checks=[]
    from kpi_report import render
    for scenario in scenarios:
        t=perf_counter()
        record, checks,*tables=build_scenario(root,scenario,dest/'data/processed/kpis'/scenario)
        record['omitted_charts']=render(dest,scenario,record,checks,*tables)
        record['seconds']=round(perf_counter()-t,4)
        records.append(record); all_checks.extend(checks)
    # Per-scenario CLI runs have their own manifests and leave the combined report untouched.
    suffix='' if tuple(scenarios)==('production','baseline') else '_'+scenarios[0]
    save(pd.DataFrame(all_checks),dest/f'logs/kpi_reconciliation{suffix}.csv')
    report=dict(scenarios=records,total_seconds=round(perf_counter()-clock,4))
    (dest/f'logs/kpi_engine_run{suffix}.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scenario',choices=['both','production','baseline'],default='both')
    p.add_argument('--output-root',type=Path)
    args=p.parse_args()
    print(json.dumps(run(scenarios=('production','baseline') if args.scenario=='both' else (args.scenario,),destination=args.output_root),indent=2))
