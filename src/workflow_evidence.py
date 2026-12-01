"""Reuse Phase 06 evidence and add the audited report-period scorecard."""
from datetime import date,timedelta
import shutil
import pandas as pd
from evidence_builder import build,number
from business_context_builder import model_handoff
from workflow_state import put,load


def prepare(root,tmp,folder,audit,meta,kpis,detector):
    scenario=audit['scenario']; day=audit['analysis_date']; weekly=audit['reporting_mode']=='weekly'
    cfg=load(tmp/'config/ai_interpretation_config.json');cfg['scenarios'][scenario]['date']=day;put(tmp/'config/ai_interpretation_config.json',cfg)
    target=tmp/'data/processed/kpis'/scenario
    if scenario=='incident':
        target=tmp/'data/processed/hybrid/holdout/inputs/kpis'
        put(target.parent/'manifest.json',meta)
        det=target.parent.parent/'detector_v3'
    else:det=tmp/'data/processed/hybrid/production_shadow/detector_v3'
    target.parent.mkdir(parents=True,exist_ok=True);target.symlink_to(kpis,target_is_directory=True)
    if scenario!='baseline':det.parent.mkdir(parents=True,exist_ok=True);det.symlink_to(detector,target_is_directory=True)
    put(tmp/'logs/kpi_engine_run.json',{'scenarios':[meta]})
    packet,_,_=build(tmp,scenario,'executive_summary')
    frame=pd.read_csv(kpis/f'fact_kpi_{"weekly" if weekly else "daily"}.csv')
    if weekly:
        start=(date.fromisoformat(day)-timedelta(days=6)).isoformat(); previous=(date.fromisoformat(day)-timedelta(days=7)).isoformat()
    else:start=day;previous=(date.fromisoformat(day)-timedelta(days=1)).isoformat()
    audit['reporting_period']={'start':start,'end':day}
    audit['phase04_run_id']=meta['run_id'];audit['quality_run_id']=meta['quality_run_id']
    source_name=f'kpis/fact_kpi_{"weekly" if weekly else "daily"}.csv'
    evidence=[]
    for r in frame.loc[frame.period_end.eq(day)].itertuples():
        past=frame.loc[frame.period_end.eq(previous)&frame.kpi_id.eq(r.kpi_id)&frame.scope.eq(r.scope)&frame.status.eq('AVAILABLE')]
        cv=number(r.value) if r.status=='AVAILABLE' else None; pv=number(past.iloc[0].value) if len(past) else None
        delta=cv-pv if cv is not None and pv is not None else None
        evidence.append(dict(evidence_id=f'P-{r.kpi_id}-{r.scope}',kpi_id=r.kpi_id,scope=r.scope,unit=r.unit,status=r.status,
            current_value=cv,previous_value=pv,absolute_change=delta,percentage_change=delta/abs(pv) if delta is not None and pv else None,
            reference={'path':source_name,'key':[r.period_end,r.kpi_id,r.scope]},reason=r.reason if isinstance(r.reason,str) else ''))
    if not evidence:raise ValueError('Requested period does not exist in engine output')
    # Feed weekly aggregates, not daily comparisons, for the KPI families in the briefing scope.
    if weekly:
        lookup={(r['kpi_id'],r['scope']):r for r in evidence}
        for e in packet['evidence']:
            if e['kind']!='kpi':continue
            row=lookup[e['kpi_id'],e['segment']['scope']]
            for k in ('current_value','previous_value','absolute_change','percentage_change','status'):e[k]=row[k]
            e['comparisons']={};e['references']=[row['reference']];e['limitations']=[row['reason']] if row['reason'] else []
    run_id=audit['run_id'];packet.update(run_id=run_id,analysis_id='A-'+run_id,reporting_period=audit['reporting_period'])
    queue=pd.read_csv(detector/'actionable.csv').fillna(''); signals=pd.read_csv(detector/'signals.csv').fillna('')
    def slice_queue(f):return f.loc[f.date.le(day)&f.end_date.ge(start)]
    priority=slice_queue(queue).to_dict('records'); monitoring=signals.loc[signals.date.between(start,day)].to_dict('records')
    if not any(e['kind']=='queue_index' for e in packet['evidence']):
        packet['evidence'].append(dict(run_id=run_id,evidence_id='I-INDEX',scenario=scenario,analysis_date=day,
            kind='queue_index',source='detector_v3',kpi_id=None,segment={},status='AVAILABLE',current_value=len(priority),
            previous_value=None,expected_value=None,absolute_change=None,percentage_change=None,historical_sample_size=None,
            data_quality_status={},source_availability='AUTHORIZED',statistical_evidence=None,business_impact=None,
            incident_severity=None,incident_priority=None,related_evidence_ids=[],
            limitations=['Experimental queue, not human-confirmed. Baseline handoff does not select detailed incident examples.'],
            references=[{'path':'priority_register.json','key':[start,day]}]))
    for e in packet['evidence']:
        e['run_id']=run_id
        for ref in e['references']:
            p=ref['path']; name=p.rsplit('/',1)[-1]
            if '/detector_v3/' in p:ref['path']='detector/'+name
            elif p.startswith('data/processed/ai_interpretation'):ref['path']='priority_register.json'
            elif 'fact_' in p:ref['path']='kpis/'+name
            elif p.endswith('data_quality_issues.csv'):ref['path']='quality_issues.csv'
            elif p.endswith('kpi_engine_run.json'):ref['path']='kpi_manifest.json'
        if e['kind']=='queue_index':
            e['current_value']=len(priority);e['critical_count']=sum(r['severity']=='CRITICAL' for r in priority)
            e['references']=[{'path':'priority_register.json','key':[start,day]}]
    put(folder/'evidence_package.json',packet);put(folder/'scorecard.json',evidence);put(folder/'priority_register.json',priority);put(folder/'monitoring_register.json',monitoring)
    (folder/'model_handoff.md').write_text(model_handoff(root,packet),encoding='utf-8')
    return packet
