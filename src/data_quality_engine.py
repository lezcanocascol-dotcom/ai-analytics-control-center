"""Run the deterministic Phase 03 checks on raw exports and reference data."""
import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import pandas as pd

from schema_validator import load_source, typed_view
from data_standardization import normalize
from quality_rules import coverage, reconcile_crm, row_rules
from quality_gate import partition
from quality_scoring import scores

ROOT=Path(__file__).resolve().parents[1]
REFERENCE=('dim_campaign','dim_date','channel_mapping','data_dictionary')
ISSUE_FIELDS='run_id timestamp issue_id rule_id source affected_date affected_record_key affected_field observed_value expected_value quality_dimension severity affected_rows recommended_action status scope input_row'.split()
CORRECTION_FIELDS='run_id timestamp source input_row affected_date affected_record_key field original_value new_value rule_id reason released'.split()


def compact(value):
    if isinstance(value,(str,int,float)):
        return value
    return json.dumps(value,ensure_ascii=False,sort_keys=True,default=str)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def csv_out(frame,path):
    path.parent.mkdir(parents=True,exist_ok=True)
    frame.to_csv(path,index=False,lineterminator='\n')


def validate_source(source, original, schema_error, refs, settings, profile, run_id, timestamp, ga=None):
    lookup={r['rule_id']:r for r in settings['rules']}
    rules={i:r for i,r in lookup.items() if r['enabled'] and (r['source']=='*' or source in r['source'])}
    issues, corrections, row_reasons, blockers, opportunities = [], [], {}, set(), {}
    fields=list(profile['types'])
    date_field=profile['date']
    natural=profile['keys']
    def cfg(key):
        return lookup[key]['threshold'] if key in lookup else settings[key]
    def active(key):
        return key in rules and set(rules[key]['required_fields']).issubset(original.columns)
    def op(rule, domain, n):
        opportunities.setdefault(rules[rule]['quality_dimension'],{})[domain]=n
    def record_key(idx):
        return compact({k:original.at[idx,k] for k in natural if k in original})
    def add(rule,scope,date,key,field,observed,expected,count,domain,faults,idx=None,block=False):
        r=rules[rule]
        if r['severity']=='CRITICAL':
            if block:
                blockers.add(rule)
            elif idx is not None:
                row_reasons.setdefault(idx,set()).add(rule)
        issues.append(dict(run_id=run_id,timestamp=timestamp,issue_id='',rule_id=rule,source=source,
            affected_date=date,affected_record_key=key,affected_field=field,observed_value=compact(observed),
            expected_value=compact(expected),quality_dimension=r['quality_dimension'],severity=r['severity'],
            affected_rows=count,recommended_action=r['recommended_action'],status='CORRECTED' if rule=='DQ21' else 'OPEN',
            scope=scope,input_row=idx+2 if idx is not None else None,_row=idx,_faults=(domain,faults)))
    def emit(rule,mask,field,observed,expected):
        if not active(rule):
            return
        op(rule,'rows',len(original))
        for idx in original.index[mask.fillna(False)]:
            value=observed.at[idx] if isinstance(observed,pd.Series) else observed
            add(rule,'RECORD',original.at[idx,date_field],record_key(idx),field,value,expected,1,'rows',{idx},idx)
    def aggregate(rule,scope,day,field,observed,expected,domain,faults,count,block=False):
        add(rule,scope,day,'',field,observed,expected,count,domain,faults,block=block)
    if active('DQ01'):
        op('DQ01','source',1)
    missing=sorted(set(fields)-set(original.columns))
    reserved=sorted({'_input_row','_rule_ids'} & set(original.columns))
    if schema_error or missing or reserved:
        if not active('DQ01'):
            raise ValueError(f'Cannot safely validate malformed source {source} with DQ01 disabled')
        aggregate('DQ01','SOURCE','','headers',{'missing':missing,'input_error':schema_error,'reserved':reserved},
                  fields,'source',{'schema'},len(original),block=True)
    if active('DQ22'):
        op('DQ22','source',1)
        if not schema_error and not missing and len(original)<cfg('DQ22'):
            aggregate('DQ22','SOURCE','','row_count',len(original),f'>= {cfg("DQ22")} rows','source',{'empty'},len(original),block=True)
    norm=original
    if not (schema_error or missing or reserved) and len(original):
        if active('DQ21'):
            norm,changes=normalize(original,source,refs['dim_campaign'])
            for idx,field,old,new in changes:
                add('DQ21','RECORD',original.at[idx,date_field],record_key(idx),field,old,new,1,'rows',set(),idx)
                corrections.append(dict(run_id=run_id,timestamp=timestamp,source=source,input_row=idx+2,
                    affected_date=original.at[idx,date_field],affected_record_key=record_key(idx),field=field,
                    original_value=old,new_value=new,rule_id='DQ21',reason='Trim/case canonicalization confirmed by campaign reference'))
        view=typed_view(norm,profile['types'],emit)
        full=norm[natural].apply(lambda s:s.str.strip().ne('')).all(axis=1)
        emit('DQ04',full & norm.duplicated(natural,keep=False),'+'.join(natural),'duplicate key group','unique natural key')
        row_rules(source,view,original,refs,cfg,profile,emit)
        coverage(source,view,refs,profile,cfg,active,op,aggregate)
        if source=='crm_subscriptions' and ga is not None and active('DQ20'):
            reconcile_crm(view,ga,refs,emit)
    if reserved:
        original=original.rename(columns={f:f'original_{f}' for f in reserved})
        norm=original
    valid,quarantine,rec=partition(original,norm,row_reasons,blockers,issues,source)
    for c in corrections:
        c['released']=c['input_row']-2 in valid.index
    rec['correction_count']=len(corrections)
    rec['issue_count']=len(issues)
    rec['cross_source_check']='APPLIED' if active('DQ20') and ga is not None and not (missing or schema_error or reserved) and len(original) else 'NOT_APPLICABLE' if source!='crm_subscriptions' else 'NOT_RUN'
    result=scores(source,settings['dimension_weights'],issues,opportunities,len(original))
    return valid,quarantine,rec,issues,corrections,result


def run(root=ROOT,input_dir=None,output_root=None,write=True,timestamp=None):
    clock=perf_counter()
    root=Path(root)
    input_dir=Path(input_dir or root/'data/raw')
    output=Path(output_root or root)
    config=root/'config/data_quality_rules.json'
    model_path=root/'config/data_generation_config.json'
    settings=json.loads(config.read_text())
    model=json.loads(model_path.read_text())
    refs={n:pd.read_csv(root/'data/reference'/f'{n}.csv',dtype=str,keep_default_na=False) for n in REFERENCE}
    for table,cols in [('dim_date',['date']),('dim_campaign',['campaign_id']),('dim_campaign',['campaign_name']),
                       ('channel_mapping',['source','medium']),('data_dictionary',['table','field'])]:
        ref=refs[table]
        if ref.empty or ref.duplicated(cols).any() or ref[cols].eq('').any().any():
            raise ValueError(f'Invalid reference keys: {table}/{cols}')
    sources=settings['sources']
    paths={n:input_dir/f'{n}.csv' for n in sources}
    frozen={n:sha(p) if p.is_file() else None for n,p in paths.items()}
    dependencies={p.relative_to(root).as_posix():sha(p) for p in [config,model_path,*[root/'data/reference'/f'{n}.csv' for n in REFERENCE]]}
    identity=json.dumps({'inputs':frozen,'dependencies':dependencies},sort_keys=True)
    run_id=hashlib.sha256(identity.encode()).hexdigest()[:20]
    timestamp=timestamp or datetime.now(timezone.utc).isoformat()
    outcomes=[]; issues=[]; corrections=[]; all_scores=[]; outputs={}
    for source in sources:
        try:
            frame,errors=load_source(paths[source])
        except (OSError,ValueError,csv.Error) as exc:
            frame,errors=pd.DataFrame(),[f'{type(exc).__name__}: {exc}']
        rows=refs['data_dictionary'].loc[lambda f:f.table.eq(source)]
        profile={**settings['source_settings'][source], 'types':dict(zip(rows.field,rows.type)),
                 'keys':rows.loc[rows.key_role.eq('PK part'),'field'].tolist(),
                 'categories':{f:list(model[k]) for f,k in [('country','countries'),('device','devices'),('landing_page','landing_pages')] if f in set(rows.field)}}
        if not profile['types'] or not profile['keys']:
            raise ValueError(f'Missing reference contract for {source}')
        ga=outputs.get('ga4_daily',(None,))[0]
        if ga is not None and (ga.empty or not {'date','campaign','country'}.issubset(ga)):
            ga=None
        valid,quarantine,rec,errs,fixes,scoring=validate_source(source,frame,errors,refs,settings,profile,run_id,timestamp,ga)
        if errors and frame.empty:
            rec['input_accounting']='UNAVAILABLE'
            rec['balanced']=None
        else:
            rec['input_accounting']='PARSED_ROWS'
        outcomes.append(rec); issues.extend(errs); corrections.extend(fixes); all_scores.extend(scoring)
        outputs[source]=(valid,quarantine)
    for number,issue in enumerate(issues,1):
        issue['issue_id']=f'{run_id}-{number:06}'
    if frozen!={n:sha(p) if p.is_file() else None for n,p in paths.items()}:
        raise ValueError('Input changed during validation; no outputs written.')
    report=dict(run_id=run_id,timestamp=timestamp,raw_sha256=frozen,contract_sha256=dependencies,
                sources=outcomes,rule_count=sum(r['enabled'] for r in settings['rules']),issue_count=len(issues),
                correction_count=len(corrections),engine_seconds=round(perf_counter()-clock,4))
    if write:
        for source,(valid,quarantine) in outputs.items():
            for folder,data in [('validated',valid),('quarantine',quarantine)]:
                csv_out(data,output/'data/processed'/folder/f'{source}.csv')
        csv_out(pd.DataFrame(issues,columns=ISSUE_FIELDS),output/'logs/data_quality_issues.csv')
        csv_out(pd.DataFrame(corrections,columns=CORRECTION_FIELDS),output/'logs/data_quality_corrections.csv')
        csv_out(pd.DataFrame(all_scores),output/'reports/data_quality_scores.csv')
        from data_quality_report import render
        render(output,report,issues,corrections,all_scores)
        report['total_seconds']=round(perf_counter()-clock,4)
        (output/'logs/data_quality_run.json').write_text(json.dumps(report,indent=2)+'\n')
    return report,issues,corrections,all_scores,outputs


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input-dir',type=Path)
    p.add_argument('--output-root',type=Path)
    opts=p.parse_args()
    report,*_=run(input_dir=opts.input_dir,output_root=opts.output_root)
    print(json.dumps(report,indent=2))
