"""Post-freeze evaluation only. Never imported by the quality engine."""
import json
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from data_quality_engine import ROOT, run, sha

EXPECTED={'AN01':'DQ04','AN02':'DQ03','AN03':'DQ17','AN04':'DQ10','AN12':'DQ18'}


def overlaps(issue,segment):
    if issue['scope']=='RECORD':
        data=json.loads(issue['affected_record_key'])
        return all(k in data and data[k] in (v if isinstance(v,list) else [v]) for k,v in segment.items())
    evidence=json.loads(issue['observed_value'])
    columns=issue['affected_field'].split('+')
    missing=[dict(zip(columns,key)) for key in evidence.get('missing_keys',[])]
    return bool(missing) and all(all(k in cell and cell[k] in (v if isinstance(v,list) else [v])
                                     for k,v in segment.items()) for cell in missing)


def main():
    freeze=ROOT/'logs/data_quality_rules_frozen.sha256'
    for line in freeze.read_text().splitlines():
        expected,path=line.split(maxsplit=1)
        if sha(ROOT/path)!=expected:
            raise ValueError(f'Rules changed after freeze: {path}')
    baseline, clean_issues,*_=run(input_dir=ROOT/'data/clean',write=False)
    observed=pd.read_csv(ROOT/'logs/data_quality_issues.csv',keep_default_na=False).to_dict('records')
    truth=pd.read_csv(ROOT/'tests/fixtures/anomaly_ground_truth.csv')
    cases=[]
    used=set()
    for row in truth.loc[truth.anomaly_id.isin(EXPECTED)].itertuples():
        hits=[i['issue_id'] for i in observed if i['source']==row.source and i['affected_date']==row.affected_date
              and i['rule_id']==EXPECTED[row.anomaly_id] and overlaps(i,json.loads(row.affected_segment))]
        used.update(hits)
        cases.append(dict(anomaly_id=row.anomaly_id,expected_rule=EXPECTED[row.anomaly_id],detected=bool(hits),issue_ids=hits))
    if set(x['anomaly_id'] for x in cases)!=set(EXPECTED):
        raise ValueError('Evaluation fixture incomplete')
    result=dict(freeze_sha256=sha(freeze),evaluated=len(cases),detected=sum(x['detected'] for x in cases),cases=cases,
                out_of_scope=truth.loc[~truth.anomaly_id.isin(EXPECTED),'anomaly_id'].tolist(),
                clean_issue_count=baseline['issue_count'],
                clean_potential_false_positive_ids=[i['issue_id'] for i in clean_issues if i['severity']!='INFO'],
                unmatched_raw_issue_ids=[i['issue_id'] for i in observed if i['issue_id'] not in used])
    (ROOT/'logs/data_quality_evaluation.json').write_text(json.dumps(result,indent=2)+'\n')
    md=['# Post-freeze Quality Evaluation','','Rules and engine files were hashed before opening the evaluation data.',
        'A match requires the expected rule, source, date and segment. Duplicate groups can yield multiple issue rows.','',
        '| Scenario | Expected rule | Result | Issue rows |','| --- | --- | --- | ---: |']
    for c in cases:
        md.append(f"| {c['anomaly_id']} | {c['expected_rule']} | {'Detected' if c['detected'] else 'Missed'} | {len(c['issue_ids'])} |")
    md += ['',f"Detected {result['detected']} of {result['evaluated']} in-scope scenarios.",
           f"Clean baseline issues: {result['clean_issue_count']}. Unmatched raw issues for review: {len(result['unmatched_raw_issue_ids'])}.",
           f"Out of scope (performance or attribution magnitude, not proven defects): {', '.join(result['out_of_scope'])}.",
           '', 'This small synthetic evaluation does not estimate operational precision or recall. The ground truth was not passed to the production engine.']
    (ROOT/'reports/data_quality_evaluation.md').write_text('\n'.join(md)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='cases'},indent=2))


if __name__=='__main__':
    main()
