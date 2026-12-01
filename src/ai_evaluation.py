"""Prepare handoffs and validate independently returned Nod interpretations."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter
from ai_analysis_validator import validate
from business_context_builder import model_handoff,compact
from briefing_generator import render
from evidence_builder import ROOT,build,load,write

OUT='data/processed/ai_interpretation'
REPORTS={'production':'ai_analysis_production.md','baseline':'ai_analysis_baseline.md','incident':'ai_incident_investigation.md','digital':'ai_analysis_digital.md'}


def prepare(root=ROOT):
    start=perf_counter(); record={}
    for key in REPORTS:
        t=perf_counter(); packet,incidents,signals=build(root,'baseline','digital_analytics') if key=='digital' else build(root,key); dest=root/OUT/key
        write(dest/'evidence_package.json',packet);write(dest/'executive_priority_list.json',incidents);write(dest/'statistical_monitoring_register.json',signals)
        write(dest/'model_context.json',compact(packet));(dest/'model_handoff.md').write_text(model_handoff(root,packet))
        record[key]=dict(run_id=packet['run_id'],date=packet['analysis_date'],mode=packet['mode'],evidence_count=len(packet['evidence']),
            queue_count=len(incidents),critical_count=sum(r['severity']=='CRITICAL' for r in incidents),signal_count=len(signals),seconds=round(perf_counter()-t,4))
    write(root/'logs/ai_preparation_results.json',dict(scenarios=record,total_seconds=round(perf_counter()-start,4)))


def finalize(root=ROOT):
    start=perf_counter(); schema=load(root/'agent/analysis_output_schema.json'); results={}; package_summary=load(root/'logs/ai_preparation_results.json')
    record=load(root/'logs/ai_interpretation_receipts.json')
    for scenario,name in REPORTS.items():
        t=perf_counter(); dest=root/OUT/scenario; pkg=load(dest/'evidence_package.json'); path=dest/'original_model_response.json'
        raw=path.read_text(); verdict=validate(raw,pkg,schema)
        earlier={}
        for attempt in sorted(dest.glob('attempt_*_model_response.txt')):
            check=validate(attempt.read_text(),pkg,schema)
            check['response_sha256']=hashlib.sha256(attempt.read_bytes()).hexdigest()
            earlier[attempt.name]=check
            write(dest/attempt.name.replace('_model_response.txt','_validation_result.json'),check)
        verdict['previous_attempts']=earlier
        verdict.update(response_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),validation_seconds=round(perf_counter()-t,4),
                       human_rubric_status='PENDING_INDEPENDENT_HUMAN_REVIEW')
        results[scenario]=verdict
        (root/'reports'/name).write_text(render(json.loads(raw) if verdict['schema_compliant'] else {},verdict,pkg))
        write(dest/'validation_result.json',verdict)
    write(root/'logs/ai_validation_results.json',results)
    summary=['# AI Interpretation Evaluation','', 'Deterministic checks throughout. No claim of independent human approval.','',
             '| Scenario | Automated status | Numeric claims | Numeric errors | Valid citations | Invalid citations |',
             '| --- | --- | ---: | ---: | ---: | ---: |']
    for s,r in results.items():
        summary.append(f"| {s} | {r['status']} | {r['numeric_claims']} | {r['numeric_errors']} | {r['valid_references']} | {r['invalid_references']} |")
        if r['errors']:summary.extend(f'- {s}: {e}' for e in r['errors'])
    summary += ['', 'Citation totals count occurrences. Numeric totals count typed claims only. Semantic grounding, usefulness, causal language beyond the lexical checks, and appropriateness of human actions require a separate reviewer. See the review rubric.']
    (root/'reports/ai_evaluation_report.md').write_text('\n'.join(summary)+'\n')
    (root/'reports/ai_business_summary.md').write_text('# AI Business Analysis Portfolio\n\n'+
        '\n'.join(f'- [{s}]({p}): {results[s]["status"]}' for s,p in REPORTS.items())+
        '\n\nThe analytical engines remain deterministic. Nod interprets compact snapshots; all drafts require independent human review. See the [evaluation](ai_evaluation_report.md).\n')
    write(root/'logs/ai_interpretation_run.json',dict(preparation=package_summary,interpretations=record,
        validation_and_rendering_seconds=round(perf_counter()-start,4)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['prepare','finalize']);x=p.parse_args()
    (prepare if x.stage=='prepare' else finalize)()
