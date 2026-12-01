"""Build small, deterministic, allowlisted evidence snapshots from Phase 03–05C outputs."""
from datetime import date,timedelta
import hashlib
import json
from pathlib import Path
import pandas as pd
from kpi_availability import authorize

ROOT=Path(__file__).resolve().parents[1]
BASE='data/processed/kpis'; HY='data/processed/hybrid'


def load(p):return json.loads(p.read_text())
def write(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
def token(*values):return hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()[:16]
def number(x):return None if pd.isna(x) else float(x)


def build(root,scenario,mode=None):
    settings=load(root/'config/ai_interpretation_config.json'); opt=settings['scenarios'][scenario]
    mode=mode or opt['mode']
    if mode not in settings['modes']:raise ValueError('Unknown interpretation mode')
    run=load(root/'logs/kpi_engine_run.json')
    if scenario=='incident':
        path=f'{HY}/holdout/inputs/kpis'; meta=load(root/f'{HY}/holdout/inputs/manifest.json'); dpath=f'{HY}/holdout/detector_v3'
    else:
        path=f'{BASE}/{scenario}'; meta=next(r for r in run['scenarios'] if r['scenario']==scenario)
        dpath=f'{HY}/production_shadow/detector_v3' if scenario=='production' else None
    gate={s['source']:s for s in meta['quality_sources']}
    specs={r['kpi_id']:r for r in load(root/'config/kpi_definitions.json')['kpis']}
    source_id=meta['run_id']; source_quality=meta['quality_run_id']
    files={}
    def read(rel):
        if rel not in files:files[rel]=hashlib.sha256((root/rel).read_bytes()).hexdigest()
        return pd.read_csv(root/rel,keep_default_na=False,na_values=[''])
    queue=read(dpath+'/actionable.csv') if dpath else pd.DataFrame()
    day=opt['date'] or str(queue.loc[queue.kpi_id.isin(['spend','conversions','cpa','ctr','cpc','platform_roas'])].sort_values(['priority','date','incident_id'],ascending=[False,True,True]).iloc[0].date)
    incident_register=[]; monitor_register=[]; evidence=[]
    run_id=token('phase06',source_id,scenario,day,mode)
    def add(id,kind,source,kpi,segment,refs,**details):
        r=dict(run_id=run_id,evidence_id=id,scenario=scenario,analysis_date=day,kind=kind,source=source,kpi_id=kpi,segment=segment,
           status='AVAILABLE',current_value=None,previous_value=None,expected_value=None,absolute_change=None,percentage_change=None,
           historical_sample_size=None,data_quality_status={},source_availability='NOT_APPLICABLE',statistical_evidence=None,
           business_impact=None,incident_severity=None,incident_priority=None,related_evidence_ids=[],limitations=[],references=refs)
        r.update(details); evidence.append(r);return r
    def limit(id,text):return add(id,'limitation','phase06',None,{},[{'path':'docs/ai_limitations.md','key':id}],limitations=[text],status='LIMITATION')
    limit('L-SYN','Synthetic data. This run supports explanation and supervised demonstration, not causal inference or external validity.')
    limit('L-MET','Advertising conversion value is not CRM revenue. Key events are not evidence of converted sessions. Zero, null and unavailable are different states.')
    if scenario=='baseline':limit('L-BASE','Clean baseline means quality checks passed, not that every movement is normal or that incidents were tested in this snapshot.')
    else:limit('L-V3','Detector v3 is experimental with low held-out protocol precision. Detected and prioritized cases are not human-confirmed.')
    for i,(name,s) in enumerate(sorted(gate.items()),1):
        if s['gate']!='PASSED':
            add(f'Q{i}','quality',name,None,{},[{'path':'logs/kpi_engine_run.json','key':f'{meta["scenario"]}/{name}'}],
               status='QUALITY_WARNING',source_availability='AUTHORIZED' if authorize(s) else 'BLOCKED',
               data_quality_status={name:s['gate']},limitations=[f'{s["gate"]}: {s.get("reason") or "Review source coverage"}'])
    if scenario=='production':
        issues=read('logs/data_quality_issues.csv')
        for (src,rid),grp in issues.groupby(['source','rule_id']):
            add('DQ-'+rid+'-'+src,'quality',src,None,{},[{'path':'logs/data_quality_issues.csv','key':x} for x in grp.issue_id],
               status='QUALITY_WARNING',source_availability='AUTHORIZED' if authorize(gate[src]) else 'BLOCKED',
               data_quality_status={src:gate[src]['gate']},limitations=[f'{rid}: {grp.iloc[0].recommended_action}; locations in cited records.'])
    daily=read(path+'/fact_kpi_daily.csv'); cmp=read(path+'/fact_kpi_comparisons.csv')
    if not daily.run_id.eq(source_id).all() or not daily.quality_run_id.eq(source_quality).all() or not cmp.run_id.eq(source_id).all():
        raise ValueError('KPI lineage mismatch')
    for r in daily.loc[daily.period_end.eq(day)&daily.kpi_id.isin(settings['metric_ids'])].itertuples():
        k=specs[r.kpi_id]
        if r.scope not in ('ALL','meta_ads_daily','google_ads_daily'):continue
        # Keep production's authorized Meta scope; do not confuse it with combined paid media.
        if r.scope!='ALL' and scenario!='production':continue
        if r.scope=='google_ads_daily' and scenario=='production':continue
        required=k['required_sources'] if r.scope=='ALL' else ([r.scope,'crm_subscriptions'] if r.kpi_id=='cac' else [r.scope])
        approved=all(authorize(gate[x]) for x in required)
        if r.status=='AVAILABLE' and not approved:raise ValueError('Blocked numeric KPI in authorized view')
        status=r.status if approved else 'UNAVAILABLE'; available=status=='AVAILABLE'
        other=cmp.loc[cmp.date.eq(day)&cmp.kpi_id.eq(r.kpi_id)&cmp.scope.eq(r.scope)&cmp.comparison.isin(['DOD','WOW'])]
        comparisons={x.comparison:{'previous_value':number(x.previous_value) if available and x.previous_status=='AVAILABLE' else None,
            'absolute_change':number(x.absolute_change) if available and x.previous_status=='AVAILABLE' else None,
            'percentage_change':number(x.percentage_change) if available and x.previous_status=='AVAILABLE' else None,
            'previous_status':x.previous_status if approved else 'UNAVAILABLE'} for x in other.itertuples()}
        p=comparisons.get('DOD',{})
        id='K-'+r.kpi_id+('' if r.scope=='ALL' else '-meta')
        add(id,'kpi','+'.join(required),r.kpi_id,{'scope':r.scope},[{'path':path+'/fact_kpi_daily.csv','key':[day,r.kpi_id,r.scope]},
            {'path':path+'/fact_kpi_comparisons.csv','key':[day,r.kpi_id,r.scope,'DOD/WOW']}],status=status,current_value=number(r.value) if available else None,
            previous_value=p.get('previous_value'),absolute_change=p.get('absolute_change'),percentage_change=p.get('percentage_change'),
            data_quality_status={x:gate[x]['gate'] for x in required},source_availability='AUTHORIZED' if approved else 'BLOCKED',
            limitations=[k['business_limitations'],str(r.reason) if pd.notna(r.reason) else ''] if not available else [k['business_limitations']],
            unit=k['unit'],comparisons=comparisons)
    if mode=='digital_analytics' and authorize(gate['ga4_daily']):
        web=read(path+'/fact_digital_analytics_daily.csv')
        if not web.run_id.eq(source_id).all() or not web.quality_run_id.eq(source_quality).all():
            raise ValueError('Digital lineage mismatch')
        subset=web.loc[web.date.eq(day)&web.coverage_status.eq('COMPLETE')]
        for field in ('channel','landing_page'):
            ranked=subset.groupby(field).sessions.sum().sort_values(ascending=False).head(3)
            for i,(category,sessions) in enumerate(ranked.items(),1):
                add(f'W-{field}-{i}','kpi','ga4_daily','sessions',{field:category},
                    [{'path':path+'/fact_digital_analytics_daily.csv','key':[day,field,category]}],current_value=int(sessions),
                    unit='count',data_quality_status={'ga4_daily':gate['ga4_daily']['gate']},source_availability='AUTHORIZED',
                    limitations=['Observed session counts, not deduplicated users or conversion rates.'])
    if dpath:
        candidates=read(dpath+'/candidates.csv'); avail=read(dpath+'/availability.csv'); signals=read(dpath+'/signals.csv')
        current=queue.loc[queue.date.le(day)&queue.end_date.ge(day)].sort_values(['priority','incident_id'],ascending=[False,True])
        for r in current.itertuples():
            incident_register.append(dict(incident_id=r.incident_id,source=r.source,kpi_id=r.kpi_id,segment=json.loads(r.segment),severity=r.severity,priority=r.priority,
                 first_detection_date=r.first_detection_date,status='PRIORITIZED_NOT_HUMAN_CONFIRMED'))
        for r in signals.loc[signals.date.eq(day)].itertuples():
            monitor_register.append(dict(signal_id=r.signal_id,kpi_id=r.kpi_id,source=r.source,segment=json.loads(r.segment),disposition=r.disposition,date=day))
        add('I-INDEX','queue_index','detector_v3',None,{},[{'path':f'data/processed/ai_interpretation/{scenario}/executive_priority_list.json','key':day},
             {'path':dpath+'/actionable.csv','key':day}],current_value=len(current),business_impact=None,source_availability='AUTHORIZED',
             critical_count=int(current.severity.eq('CRITICAL').sum()),limitations=['Full critical queue retained locally, with only a short sample sent to the model. Prioritized does not mean confirmed.'])
        for i,r in enumerate(current.head(settings['detail_limit']).itertuples(),1):
            cand=candidates.loc[candidates.incident_id.eq(r.incident_id)&candidates.date.le(day)].sort_values('date').iloc[-1]
            required=cand.source.split('+')
            if not all(authorize(gate[x]) for x in required) or cand.state!='EVALUABLE':raise ValueError('Incident from blocked source')
            past=(date.fromisoformat(cand.date)-timedelta(days=1)).isoformat()
            av=avail.loc[avail.date.eq(past)&avail.source.eq(cand.source)&avail.kpi_id.eq(cand.kpi_id)&avail.segment.eq(cand.segment)&avail.state.eq('EVALUABLE')]
            previous=number(av.iloc[0].observed) if len(av) else None
            current_value=number(cand.observed); expected=number(cand.expected)
            delta=current_value-expected
            add(f'I{i}','incident',r.source,r.kpi_id,json.loads(r.segment),[
                {'path':dpath+'/candidates.csv','key':cand.candidate_id},{'path':dpath+'/actionable.csv','key':r.incident_id},
                {'path':dpath+'/availability.csv','key':[past,r.source,r.kpi_id,r.segment]}],current_value=current_value,previous_value=previous,
                expected_value=expected,absolute_change=delta,percentage_change=delta/abs(expected) if expected else None,historical_sample_size=int(cand.historical_n),
                data_quality_status={x:gate[x]['gate'] for x in required},source_availability='AUTHORIZED',
                statistical_evidence=dict(method=cand.method,history_last=cand.history_last,business_rule=bool(cand.business_rule),
                    band_crossing=bool(cand.statistical_crossing),persistent=bool(cand.persistent)),
                business_impact=number(cand.impact_proxy),impact_unit=cand.impact_unit,incident_severity=r.severity,incident_priority=number(r.priority),
                limitations=['Changes are versus the prior expectation, not the previous day. Impact is a proxy, not realized financial loss.'],related_evidence_ids=['I-INDEX','L-V3'],
                observation_date=cand.date,incident_id=r.incident_id)
    packet=dict(run_id=run_id,analysis_id='A-'+run_id,scenario=scenario,analysis_date=day,mode=mode,quality_run_id=source_quality,
       phase04_run_id=source_id,evidence=evidence,input_sha256=files)
    return packet,incident_register,monitor_register
