"""Independent checks of the interpretation boundary and delivered run."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from evidence_builder import ROOT,build,load
from ai_analysis_validator import validate
from business_context_builder import compact
from briefing_generator import render
from holdout_evaluation import verify

BASE=ROOT/'data/processed/ai_interpretation'
SCHEMA=load(ROOT/'agent/analysis_output_schema.json')


def sources(name):
    p=BASE/name
    return load(p/'evidence_package.json'),load(p/'original_model_response.json')


def check(p,r):return validate(json.dumps(r),p,SCHEMA)


@pytest.mark.parametrize('name',['production','baseline','incident','digital'])
def test_delivered_drafts_pass_but_require_human_review(name):
    p,r=sources(name); verdict=check(p,r)
    assert verdict['status']=='PASSED_AUTOMATED_HUMAN_REVIEW_REQUIRED'
    assert r['human_review_required'] and verdict['numeric_claims']>0


def test_blocked_sources_and_missing_metric_are_not_zero():
    p,r=sources('production'); by={x['evidence_id']:x for x in p['evidence']}
    for key in ('K-spend','K-sessions','K-session_conversion_rate'):
        assert by[key]['current_value'] is None and key in r['unavailable_metrics']
    assert by['K-spend-meta']['current_value']>0
    r['verified_findings'][0]['evidence_ids'].append('K-sessions')
    r['verified_findings'][0]['numeric_claims'].append({'evidence_id':'K-sessions','field':'current_value','value':0})
    got=check(p,r); assert got['numeric_errors']==1 and got['status']=='PENDING_REVIEW'


def test_wrong_number_bad_reference_and_schema_errors():
    p,r=sources('baseline'); r['verified_findings'][0]['numeric_claims'][0]['value']+=1
    r['referenced_evidence'].append('unknown'); got=check(p,r)
    assert got['numeric_errors']==1 and got['invalid_references']==1
    del r['human_review_required']; assert not check(p,r)['schema_compliant']


def test_recommendations_and_hypotheses_must_be_traced():
    p,r=sources('baseline'); a=r['recommended_actions'][0];a['finding_ids']=[];a['limitation_ids']=[]
    r['hypotheses'][0]['statement']='An unsupported cause'
    assert {'Untraced recommendation','Hypothesis must be explicitly labeled'}<=set(check(p,r)['errors'])


def test_invalid_json_never_renders_claims():
    p,_=sources('production'); v=validate('{"x":0,"x":4}',p,SCHEMA)
    assert v['status']=='PENDING_REVIEW' and not v['schema_compliant']
    assert 'No interpretation is released' in render({},v,p)


@pytest.mark.parametrize('name,scenario,mode',[('production','production',None),('baseline','baseline',None),('incident','incident',None),('digital','baseline','digital_analytics')])
def test_package_is_reproducible_exactly_and_sources_exist(name,scenario,mode):
    p,inc,signals=build(ROOT,scenario,mode)
    saved,raw=sources(name)
    assert p==saved and p==build(ROOT,scenario,mode)[0]
    for rel,digest in p['input_sha256'].items():
        assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==digest
        assert '/clean/' not in rel and 'ground_truth' not in rel and 'fixtures' not in rel
    assert {'expected_detection','affected_record_key','transaction_id'}.isdisjoint(str(compact(p)).split())
    ids={x['evidence_id'] for x in p['evidence']}
    for e in p['evidence']:
        assert set(e['related_evidence_ids'])<=ids
        for ref in e['references']:assert (ROOT/ref['path']).is_file()
    if inc:
        assert int(next(e for e in p['evidence'] if e['evidence_id']=='I-INDEX')['critical_count'])==sum(x['severity']=='CRITICAL' for x in inc)
        assert inc==load(BASE/name/'executive_priority_list.json')


def test_scenario_id_isolation_and_frozen_detectors():
    p,r=sources('production'); x,_=sources('incident'); assert p['run_id']!=x['run_id']
    assert check(x,r)['status']=='PENDING_REVIEW'
    for name in ('detector_v2_frozen.json','detector_v3_frozen.json'):verify(ROOT,ROOT/'logs'/name)
