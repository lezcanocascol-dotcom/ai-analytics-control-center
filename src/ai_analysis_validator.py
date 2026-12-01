"""Fail closed on ungrounded structured numbers and unsupported citations."""
import json
import math
import re
from recommendation_validator import errors_for_actions

NUMERIC_FIELDS={'current_value','previous_value','expected_value','absolute_change','percentage_change','historical_sample_size','business_impact','incident_priority'}


def schema_errors(x,s,path='$'):
    errors=[];kind=s.get('type')
    if 'enum' in s and x not in s['enum']:return [f'{path}: outside enum']
    if 'const' in s and x is not s['const']:return [f'{path}: mandatory constant missing']
    if kind=='object':
        if not isinstance(x,dict):return [f'{path}: expected object']
        p=s['properties'];keys=set(x)
        errors += [f'{path}.{k}: required' for k in sorted(set(s['required'])-keys)]
        errors += [f'{path}.{k}: unexpected' for k in sorted(keys-set(p))]
        for k in keys&set(p):errors+=schema_errors(x[k],p[k],path+'.'+k)
    elif kind=='array':
        if not isinstance(x,list):return [f'{path}: expected array']
        if len(x)<s.get('minItems',0):errors.append(f'{path}: too few items')
        if s.get('uniqueItems') and len({json.dumps(v,sort_keys=True) for v in x})!=len(x):errors.append(f'{path}: duplicate items')
        for i,v in enumerate(x):errors+=schema_errors(v,s['items'],f'{path}[{i}]')
    elif kind=='string' and (not isinstance(x,str) or len(x.strip())<s.get('minLength',0)):errors.append(f'{path}: invalid string')
    elif kind=='number' and (type(x) not in (int,float) or not math.isfinite(x)):errors.append(f'{path}: invalid number')
    return errors


def validate(text,pkg,schema):
    errors=[]; ids=[]; numeric=0; invalid_num=0
    def no_constant(x):raise ValueError(f'Invalid JSON constant: {x}')
    def unique(pairs):
        r={}
        for k,v in pairs:
            if k in r:raise ValueError(f'Duplicate JSON key: {k}')
            r[k]=v
        return r
    try:out=json.loads(text,parse_constant=no_constant,object_pairs_hook=unique)
    except (ValueError,TypeError) as exc:
        return {'status':'PENDING_REVIEW','errors':[str(exc)],'schema_compliant':False,'numeric_claims':0,'numeric_errors':0,'valid_references':0,'invalid_references':0}
    errors=schema_errors(out,schema); schema_ok=not errors
    index={r['evidence_id']:r for r in pkg['evidence']}
    if schema_ok:
        for field in ('analysis_id','run_id','analysis_date','scenario','mode'):
            if out[field]!=pkg[field]:errors.append(f'{field}: package metadata mismatch')
        cited=set(out['referenced_evidence']); ids.extend(out['referenced_evidence'])
        find={f['finding_id']:f for f in out['verified_findings']}
        if len(find)!=len(out['verified_findings']):errors.append('Duplicate finding id')
        prose=[out['executive_summary'],*out['unresolved_questions']]
        usable=lambda item:item.get('status')=='AVAILABLE' and item.get('source_availability')!='BLOCKED'
        for f in out['verified_findings']:
            refs=set(f['evidence_ids']);ids.extend(f['evidence_ids']);prose.append(f['statement'])
            if not refs<=cited:errors.append('Finding reference not declared')
            if any(index.get(i,{}).get('kind')=='kpi' and not usable(index[i]) for i in refs if i in index):
                errors.append('Unavailable KPI cited as verified performance')
            for c in f['numeric_claims']:
                numeric+=1; eid=c['evidence_id']; field=c['field']; ids.append(eid)
                original=index.get(eid,{})
                n=original.get(field)
                if (field not in NUMERIC_FIELDS or eid not in refs or not usable(original) or n is None or
                    type(n) not in (float,int) or c['value']!=n):
                    invalid_num+=1;errors.append(f'{eid}.{field}: numeric mismatch or unauthorized value')
        for h in out['hypotheses']:
            ids.extend(h['evidence_ids']);prose.extend([h['statement'],h['missing_information']])
            if not h['statement'].startswith('Hypothesis:'):errors.append('Hypothesis must be explicitly labeled')
            if not set(h['evidence_ids'])<=cited:errors.append('Hypothesis reference not declared')
        mapping={'unavailable_metrics':lambda r:r.get('kind')=='kpi' and not usable(r),
              'data_quality_warnings':lambda r:r.get('kind')=='quality','limitations':lambda r:r.get('kind')=='limitation',
              'executive_priorities':lambda r:r.get('kind') in ('kpi','incident','queue_index','quality') and (r.get('kind')!='kpi' or usable(r))}
        for field,appropriate in mapping.items():
            ids.extend(out[field]);
            if not set(out[field])<=cited or not all(appropriate(index.get(i,{})) for i in out[field]):errors.append(f'{field}: wrong reference type or not declared')
        mandatory_unavailable={i for i,r in index.items() if r['kind']=='kpi' and not usable(r)}
        if set(out['unavailable_metrics'])!=mandatory_unavailable:errors.append('Missing unavailable KPI disclosures')
        if set(out['data_quality_warnings'])!={i for i,r in index.items() if r['kind']=='quality'}:errors.append('Missing quality disclosures')
        if set(out['limitations'])!={i for i,r in index.items() if r['kind']=='limitation'}:errors.append('Missing limitations')
        reviewed=[]
        for r in out['incident_investigations']:
            eid=r['evidence_id']; ids.append(eid);reviewed.append(eid)
            if index.get(eid,{}).get('kind')!='incident' or eid not in find.get(r['finding_id'],{}).get('evidence_ids',[]):errors.append('Incident not traced to its verified finding')
            if any(not x.startswith('Hypothesis:') for x in r['potential_hypotheses']):errors.append('Unlabeled incident hypothesis')
            prose.extend([r[k] for k in ('business_relevance','missing_information','recommended_investigation','expected_next_action','suggested_team')]+r['potential_hypotheses'])
        if len(set(reviewed))!=len(reviewed) or set(reviewed)!={i for i,e in index.items() if e['kind']=='incident'}:errors.append('Incident investigation coverage mismatch')
        if 'I-INDEX' in index and 'I-INDEX' not in out['executive_priorities']:errors.append('Full priority index missing')
        for r in out['recommended_actions']:
            prose.extend([r['action'],r['suggested_team']]);ids.extend(r['limitation_ids'])
        for value in prose:
            if re.search(r'\d|\bpercent(age)? points?\b',value,re.I):errors.append('Numerical prose outside typed claims')
            if re.search(r'\b(proves? causation|confirmed cause|caused by|guarantees?|pause campaigns|change budgets|send an email|reallocate spend)\b',value,re.I):errors.append('Prohibited causal or execution wording')
        errors+=errors_for_actions(out,index)
    invalid=sum(i not in index for i in ids)
    if invalid:errors.append('Unknown evidence reference')
    return dict(status='PENDING_REVIEW' if errors else 'PASSED_AUTOMATED_HUMAN_REVIEW_REQUIRED',errors=errors,schema_compliant=schema_ok,
                numeric_claims=numeric,numeric_errors=invalid_num,valid_references=len(ids)-invalid,invalid_references=invalid)
