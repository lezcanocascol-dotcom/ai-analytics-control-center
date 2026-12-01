"""Render verified JSON hypotheses and claims; never repair a failed response."""


def render(out,verdict,packet):
    if verdict['status']!='PASSED_AUTOMATED_HUMAN_REVIEW_REQUIRED':
        return '# Pending review\n\nAutomated validation failed. Original response retained separately. No interpretation is released.\n'
    index={e['evidence_id']:e for e in packet['evidence']}
    md=[f"# Business Brief | {packet['scenario']}", '',f"Snapshot: {packet['analysis_date']}. Analysis: `{packet['analysis_id']}`.",
        '', '**Draft. Human review required.**', '',out['executive_summary'],'','## Executive priority list']
    md.extend(f'- `{i}`: {index[i]["kpi_id"] or index[i]["source"]}' for i in out['executive_priorities'])
    md+=['','## Verified findings']
    for f in out['verified_findings']:
        refs=', '.join(f'`{e}`' for e in f['evidence_ids']);md.append(f'- **{f["finding_id"]}:** {f["statement"]} [{refs}]')
        for c in f['numeric_claims']:
            e=index[c['evidence_id']]; val=c['value']
            unit='ratio' if c['field']=='percentage_change' else (e.get('impact_unit','') if c['field']=='business_impact' else e.get('unit','') if c['field'] in ('current_value','previous_value','expected_value','absolute_change') else '')
            md.append(f'  - `{c["evidence_id"]}.{c["field"]}`: {val!r} {unit}'.rstrip())
    md+=['','## Hypotheses, not confirmed causes']
    md.extend(f'- {h["statement"]} Missing: {h["missing_information"]} ({", ".join(h["evidence_ids"])})' for h in out['hypotheses'])
    md+=['','## Investigations']
    for i in out['incident_investigations']:
        md+=['',f"### {i['evidence_id']} | {i['category']}",i['business_relevance'],
              *[f'- {h}' for h in i['potential_hypotheses']],f"- Missing: {i['missing_information']}",
              f"- Investigate: {i['recommended_investigation']}",f"- Next: {i['expected_next_action']} ({i['suggested_team']}). Human review required."]
    md+=['','## Recommended actions']; md.extend(f'- {r["action"]} ({r["suggested_team"]}; {", ".join(r["finding_ids"]+r["limitation_ids"])})' for r in out['recommended_actions'])
    md+=['','## Unavailable metrics, quality flags and limitations']
    for id in out['unavailable_metrics']+out['data_quality_warnings']+out['limitations']:
        i=index[id];md.append(f'- `{id}`: {i["status"]}. '+ ' '.join(filter(None,i['limitations'])))
    md+=['','## Open questions'];md.extend('- '+u for u in out['unresolved_questions'])
    md+=['','## Evidence index']
    for id in out['referenced_evidence']:
        md.append('- `'+id+'`: '+'; '.join(f'`{r["path"]}` ({r["key"]})' for r in index[id]['references']))
    return '\n'.join(md)+'\n'
