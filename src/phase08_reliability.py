"""Evaluate untouched actual model responses, separate from end-to-end fixtures."""
from time import perf_counter
from evidence_builder import ROOT
from workflow_state import load,put
from ai_retry_manager import submit
from tempfile import TemporaryDirectory
from pathlib import Path


def evaluate(root=ROOT):
    times=load(root/'logs/ai08_delivery_times.json');schema=load(root/'agent/analysis_output_schema.json');rows=[]
    for key in 'ABC':
        run=root/load(root/f'reports/workflow_demo/{key}.json')['folder'];packet=load(run/'evidence_package.json');local=root/f'data/processed/phase08/ai/{key}'
        with TemporaryDirectory() as d:
            for i,f in enumerate(sorted(local.glob('attempt_*.txt'))):
                t=perf_counter();r=submit(Path(d),f.read_bytes(),packet,schema,2);r.update(scenario=packet['scenario'],run_id=packet['run_id'],validation_seconds=round(perf_counter()-t,6),delegation_wall_seconds=times[key][i],human_semantic_review='PENDING');rows.append(r)
                put(local/f'{f.stem}_validation.json',r)
                if r['state']=='ACCEPTED_DRAFT':break
    accepted=[r for r in rows if r['state']=='ACCEPTED_DRAFT'];first=sum(r['ordinal']==1 for r in accepted)
    totals=dict(attempts=len(rows),accepted=len(accepted),rejected=len(rows)-len(accepted),first_attempt_acceptance=first/3,acceptance_at_observed_stop=len(accepted)/3,
        fallbacks_observed=sum(r['state']=='FALLBACK' for r in rows),pending_retry=sum(not any(x['state'] in ('ACCEPTED_DRAFT','FALLBACK') for x in rows if x['scenario']==r['scenario']) for r in rows if r['ordinal']==1),
        schema_compliant=sum(r.get('schema_compliant',False) for r in rows),unsupported_factual_claims=None,semantic_review='PENDING_INDEPENDENT_HUMAN_REVIEW')
    totals.update({k:sum(r.get(k,0) for r in rows) for k in ('numeric_claims','numeric_errors','valid_references','invalid_references')})
    put(root/'logs/ai_reliability_results.json',dict(totals=totals,attempts=rows))


if __name__=='__main__':evaluate()
