"""Independent, small data-quality fixtures; no Phase 02 labels or clean exports."""
import json
from pathlib import Path
import sys

import pandas as pd
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from data_quality_engine import ROOT, run, sha
from quality_scoring import scores

SOURCE='ga4_daily'
COLUMNS='date landing_page source medium campaign channel device country users sessions engaged_sessions key_events'.split()
DAYS=['2024-06-01','2024-06-02']


@pytest.fixture
def sandbox(tmp_path):
    cfg=tmp_path/'config'; cfg.mkdir()
    settings=json.loads((ROOT/'config/data_quality_rules.json').read_text())
    settings['sources']=[SOURCE]
    (cfg/'data_quality_rules.json').write_text(json.dumps(settings))
    (cfg/'data_generation_config.json').write_text(json.dumps(dict(countries=['PT'],devices=['desktop'],landing_pages=['/'])) )
    refs=tmp_path/'data/reference'; refs.mkdir(parents=True)
    raw=tmp_path/'data/raw'; raw.mkdir()
    def put(name,rows,cols):
        pd.DataFrame(rows,columns=cols.split()).to_csv(refs/f'{name}.csv',index=False)
    put('dim_date',[(d,) for d in DAYS],'date')
    put('dim_campaign',[('CID','fixture_campaign','Organic Search','search','organic')],
        'campaign_id campaign_name channel source medium')
    put('channel_mapping',[('search','organic','Organic Search')],'source medium channel')
    put('data_dictionary',[(SOURCE,name,'date' if i==0 else 'integer' if i>=8 else 'string',
                           'PK part' if i in (0,1,2,3,4,6,7) else 'attribute') for i,name in enumerate(COLUMNS)],
        'table field type key_role')
    frame=pd.DataFrame([(date,'/','search','organic','fixture_campaign','Organic Search','desktop','PT',7,10,5,2)
                        for date in DAYS],columns=COLUMNS)
    return tmp_path,raw/f'{SOURCE}.csv',frame


def execute(sandbox, frame):
    root,path,_=sandbox
    frame.to_csv(path,index=False)
    return run(root,write=False,timestamp='2024-06-02T00:00:00Z')


@pytest.mark.parametrize('mutate,rule',[
    (lambda f:pd.concat([f,f.iloc[:1]]),'DQ04'),
    (lambda f:f.assign(users=['',7]),'DQ03'),
    (lambda f:f.drop(columns='sessions'),'DQ01'),
    (lambda f:f.assign(users=['abc',7]),'DQ02'),
    (lambda f:f.assign(users=[-1,7]),'DQ06'),
    (lambda f:f.assign(campaign=['UNKNOWN','fixture_campaign']),'DQ08'),
    (lambda f:f.assign(date=['2024-02-31',DAYS[1]]),'DQ05'),
    (lambda f:f.assign(engaged_sessions=[12,5]),'DQ11'),
    (lambda f:f.iloc[:1],'DQ16'),
    (lambda f:f.iloc[:0],'DQ22'),
])
def test_critical_rules_and_gate(sandbox,mutate,rule):
    results,issues,*_=execute(sandbox,mutate(sandbox[2]))
    row=results['sources'][0]
    assert rule in {i['rule_id'] for i in issues}
    assert row['gate']=='FAILED' and not row['kpi_eligible'] and row['balanced']
    assert row['input_rows']==row['validated_rows']+row['quarantine_rows']


def test_verified_utm_normalization(sandbox):
    frame=sandbox[2].assign(medium=[' Organic ','organic'])
    r,issues,corrections,_,out=execute(sandbox,frame)
    assert r['sources'][0]['gate']=='PASSED'
    assert {i['rule_id'] for i in issues}=={'DQ21'}
    assert out[SOURCE][0].medium.tolist()==['organic','organic']
    assert corrections[0]['original_value']==' Organic ' and corrections[0]['released']


def test_unknown_utm_is_not_inferred(sandbox):
    data=sandbox[2].assign(medium=['invalid','organic'])
    r,issues,corrections,_,out=execute(sandbox,data)
    assert r['sources'][0]['quarantine_rows']==1
    assert {i['rule_id'] for i in issues}=={'DQ10'} and corrections==[]
    assert out[SOURCE][1].medium.tolist()==['invalid']


def test_reproducibility_and_input_integrity(sandbox):
    root,path,frame=sandbox
    first=execute(sandbox,frame.assign(users=[-1,7]))
    before=sha(path)
    second=run(root,write=False,timestamp=first[0]['timestamp'])
    assert sha(path)==before
    for run_result in (first,second):
        run_result[0].pop('engine_seconds')
    assert first[:4]==second[:4]
    for a,b in zip(first[4][SOURCE],second[4][SOURCE]):
        pd.testing.assert_frame_equal(a,b)


def test_score_deduplicates_failures_and_excludes_na():
    issue=dict(quality_dimension='Validity',severity='CRITICAL',_faults=('rows',{2}))
    result=scores('test',{'Validity':1,'Freshness':1},[issue,issue],{'Validity':{'rows':4}},4)
    assert result[0]['failed_opportunities']==1 and result[0]['score']==75
    assert result[1]['score'] is None and result[2]['score']==75
    assert scores('empty',{'Validity':1},[],{},0)[-1]['score']==0


def test_missing_source_has_no_fabricated_row_accounting(sandbox):
    r,issues,*_=run(sandbox[0],write=False)
    record=r['sources'][0]
    assert record['gate']=='FAILED' and record['input_accounting']=='UNAVAILABLE' and record['balanced'] is None
    assert [i['rule_id'] for i in issues]==['DQ01']
