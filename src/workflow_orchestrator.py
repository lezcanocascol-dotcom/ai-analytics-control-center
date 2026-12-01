"""Run, diagnose, or resume a supervised historical reporting workflow."""
import argparse,hashlib,json,shutil,sys,tempfile
from datetime import date
from pathlib import Path
from time import perf_counter
from zoneinfo import ZoneInfo
from evidence_builder import ROOT
from workflow_state import Tracker,digest,load,put,now
from execution_registry import reserve
from workflow_inputs import plan,stage,quality_stage,build_scenario
from workflow_evidence import prepare
from workflow_reports import generate
from hybrid_anomaly_detector import analyze,record
from incident_registry import observe,decide
from ai_retry_manager import submit,attempts
from holdout_evaluation import verify

STEPS=['input_validation','data_quality','quality_gate','kpi_calculation','hybrid_detection','evidence_package','ai_interpretation','ai_output_validation','report_generation','audit_logging','human_review']


def start(root,scenario,day,mode,zone,execution_date=None,dry=False,reprocess=False,output=None):
    start_clock=perf_counter();day=date.fromisoformat(day).isoformat();ZoneInfo(zone)
    if execution_date:execution_date=date.fromisoformat(execution_date).isoformat()
    if mode=='weekly' and date.fromisoformat(day).weekday()!=6:raise ValueError('Weekly periods must end Sunday')
    config=load(root/'config/workflow_config.json'); report=load(root/'config/reporting_config.json')
    if scenario not in config['scenarios'] or mode not in ('daily','weekly'):raise ValueError('Invalid scenario or mode')
    if type(config['max_ai_retries']) is not int or not 0<=config['max_ai_retries']<=10:raise ValueError('Invalid retry limit')
    dep={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in
         [*sorted((root/'config').glob('*.json')),*sorted((root/'src').glob('*.py')),*sorted((root/'agent').glob('*.*'))] if p.is_file()}
    config_hash=digest(dep); inputs=plan(root,scenario,day);input_hash=inputs[-2]
    key=digest([scenario,day,mode,zone,input_hash,config_hash])[:20]
    if dry:return {'status':'DRY_RUN','run_key':key,'scenario':scenario,'analysis_date':day,'mode':mode,'timezone':zone,'steps':STEPS,
                   'missing_sources':[s for s,p in inputs[0].items() if not p.is_file()],'writes':False}
    out=Path(output or root/config['output_root']).resolve();folder,fresh=reserve(out,key,reprocess)
    if not fresh:return {'status':'REUSED','folder':str(folder),'run_id':key+'-'+folder.name}
    started=now(zone);audit=dict(run_id=key+'-'+folder.name,scenario=scenario,analysis_date=day,execution_date=execution_date or started[:10],
      started_at=started,completed_at=None,reporting_mode=mode,timezone=zone,execution_status='FAILED',release_status='HUMAN_REVIEW_REQUIRED',
      input_data_hash=input_hash,configuration_hash=config_hash,input_file_hashes=inputs[-1],executed_steps=[],skipped_steps=[],source_availability={},
      input_records={},processed_records={},detected_incidents=0,ai_attempts=[],ai_validation_status='NOT_REQUESTED',generated_files=[],execution_time=None,
      errors=[],warnings=[],human_review_required=True,max_ai_retries=config['max_ai_retries'])
    path=folder/'audit.json';put(path,audit);tr=Tracker(audit,path)
    try:
        f=verify(root,root/'logs/detector_v3_frozen.json')
        with tempfile.TemporaryDirectory() as work:
            tmp=Path(work);tr.step('input_validation',stage,root,tmp,inputs,day)
            qual,_=tr.step('data_quality',quality_stage,tmp,inputs[3],folder)
            def gate():
                audit['source_availability']={s['source']:s['gate'] for s in qual['sources']}
                audit['input_records']={s['source']:s['input_rows'] if s['input_accounting']=='PARSED_ROWS' else None for s in qual['sources']}
                states=set(audit['source_availability'].values());audit['warnings']=[f'{s}: {g}' for s,g in audit['source_availability'].items() if g!='PASSED']
                if 'PASSED' not in states and 'PASSED_WITH_WARNINGS' not in states:raise ValueError('No quality-authorized source')
                audit['execution_status']='PARTIAL_SUCCESS' if 'FAILED' in states else 'SUCCESS_WITH_WARNINGS' if audit['warnings'] else 'SUCCESS'
            tr.step('quality_gate',gate)
            kpis=folder/'kpis';meta,*_=tr.step('kpi_calculation',build_scenario,tmp,'production' if scenario=='production' else 'baseline',kpis)
            audit['processed_records']=meta['rows_processed'];put(folder/'kpi_manifest.json',meta)
            def detect():
                run=analyze(kpis,meta,load(root/'config/anomaly_detection_config_v3.json'),[f['selected']],f'workflow_{scenario}')[f['selected']]
                record(run,folder/'detector');audit['detected_incidents']=len(run['incidents']);audit['detector_critical_incidents']=len(run['critical'])
                return run['incidents']
            incidents=tr.step('hybrid_detection',detect)
            tr.step('evidence_package',prepare,root,tmp,folder,audit,meta,kpis,folder/'detector')
            audit['skipped_steps']=[{'step':'ai_interpretation','reason':'Optional separate Nod handoff; report does not wait'},
                {'step':'ai_output_validation','reason':'No response submitted'},{'step':'human_review','reason':'Independent reviewer pending'}]
            audit['generated_files']=tr.step('report_generation',generate,folder,audit,report)
            def persist():
                # Store the observed lifecycle snapshot per run; no backtest can overwrite global human decisions.
                put(folder/'incident_registry.json',observe({},incidents,scenario,audit['run_id']))
                put(folder/'review_state.json',{'status':'HUMAN_REVIEW_REQUIRED','approved':False})
            tr.step('audit_logging',persist)
    except Exception as exc:
        audit['execution_status']='FAILED'
        if not audit['errors']:audit['errors'].append(f'{type(exc).__name__}: {exc}')
    audit['execution_time']=round(perf_counter()-start_clock,4);audit['completed_at']=now(zone);put(path,audit)
    return {'status':audit['execution_status'],'folder':str(folder),'run_id':audit['run_id'],'errors':audit['errors']}


def resume(root,folder,response,fixture=False,access_error=False):
    folder=folder.resolve();audit=load(folder/'audit.json');path=folder/'audit.json';tr=Tracker(audit,path)
    if audit['execution_status']=='FAILED':raise ValueError('Failed run cannot accept a response')
    if load(folder/'review_state.json')['approved']:raise ValueError('Approved report may not be changed')
    raw=response.read_bytes(); packet=load(folder/'evidence_package.json'); schema=load(root/'agent/analysis_output_schema.json')
    verdict=tr.step('ai_output_validation',lambda:submit(folder/'ai_attempts',raw,packet,schema,audit['max_ai_retries'],fixture=fixture,access_error=access_error))
    audit['ai_attempts']=attempts(folder/'ai_attempts');audit['ai_validation_status']=verdict['state']
    if verdict['state']=='FALLBACK':audit['release_status']='AI_VALIDATION_FAILED';audit['warnings'].append('AI retries exhausted; deterministic report only.')
    else:audit['release_status']='HUMAN_REVIEW_REQUIRED'
    audit['skipped_steps']=[s for s in audit['skipped_steps'] if s['step']=='human_review']
    audit['executed_steps'].append({'step':'ai_interpretation','status':'FIXTURE' if fixture else 'EXTERNAL_NOD_RESPONSE_RECEIVED','seconds':None})
    candidate=json.loads(raw) if verdict['state']=='ACCEPTED_DRAFT' and not fixture else None
    if verdict['state'] in ('FALLBACK','ACCEPTED_DRAFT'):
        # Never overwrite the original deterministic report; render the submitted outcome separately.
        version=folder/'ai_attempts'/f'attempt_{verdict["ordinal"]:02}'/'release';version.mkdir()
        for name in ('scorecard.json','priority_register.json','evidence_package.json','quality_issues.csv','detector'):
            (version/name).symlink_to(folder/name,target_is_directory=name=='detector')
        files=tr.step('report_generation_after_ai',generate,version,audit,load(root/'config/reporting_config.json'),candidate)
        audit['generated_files'] += [str((version/f).relative_to(folder)) for f in files]
        for name in ('scorecard.json','priority_register.json','evidence_package.json','quality_issues.csv','detector'):(version/name).unlink()
    audit['execution_time']=round(sum(x['seconds'] or 0 for x in audit['executed_steps']),4)
    audit['completed_at']=now(audit['timezone']);put(path,audit);return verdict


def diagnostic(folder,step):
    paths={'input_validation':'audit.json','data_quality':'quality_manifest.json','quality_gate':'kpi_manifest.json',
           'kpi_calculation':'scorecard.json','hybrid_detection':'detector/incidents.csv','evidence_package':'evidence_package.json',
           'ai_output_validation':'ai_attempts','report_generation':'deliverables','audit_logging':'audit.json','human_review':'review_state.json'}
    p=folder/paths[step]
    if not p.exists():raise FileNotFoundError(p)
    return {'step':step,'artifact':str(p),'details':load(p) if p.suffix=='.json' and step not in ('evidence_package','kpi_calculation') else None}


def main():
    parser=argparse.ArgumentParser(description=__doc__);cmd=parser.add_subparsers(dest='command',required=True)
    for key in ('run','dry-run'):
        p=cmd.add_parser(key);p.add_argument('--scenario',choices=['production','baseline','incident'],required=True);p.add_argument('--analysis-date',required=True)
        p.add_argument('--execution-date');p.add_argument('--mode',choices=['daily','weekly'],default='daily');p.add_argument('--timezone',default='Europe/Madrid')
        p.add_argument('--reprocess',action='store_true');p.add_argument('--output',type=Path)
    p=cmd.add_parser('submit-ai');p.add_argument('folder',type=Path);p.add_argument('response',type=Path);p.add_argument('--fixture',action='store_true');p.add_argument('--access-error',action='store_true')
    p=cmd.add_parser('diagnostic');p.add_argument('folder',type=Path);p.add_argument('step',choices=[s for s in STEPS if s!='ai_interpretation'])
    p=cmd.add_parser('review-incident');p.add_argument('folder',type=Path);p.add_argument('key');p.add_argument('state');p.add_argument('--reviewer',required=True);p.add_argument('--notes',required=True)
    a=parser.parse_args()
    if a.command in ('run','dry-run'):result=start(ROOT,a.scenario,a.analysis_date,a.mode,a.timezone,a.execution_date,a.command=='dry-run',a.reprocess,a.output)
    elif a.command=='submit-ai':result=resume(ROOT,a.folder,a.response,a.fixture,a.access_error)
    elif a.command=='diagnostic':result=diagnostic(a.folder,a.step)
    else:
        p=a.folder/'incident_registry.json';db=load(p);decide(db[a.key],a.state,a.reviewer,a.notes,load(a.folder/'audit.json')['timezone']);put(p,db);result={'status':a.state,'key':a.key}
    print(json.dumps(result,indent=2,ensure_ascii=False));return 1 if result.get('status')=='FAILED' else 0


if __name__=='__main__':sys.exit(main())
