"""Deterministic traceability checks; usefulness remains for human review."""


def errors_for_actions(response,evidence):
    errors=[]
    known={r['finding_id'] for r in response['verified_findings']}
    seen=set()
    for r in response['recommended_actions']:
        if r['action_id'] in seen:errors.append('Duplicate action_id')
        seen.add(r['action_id'])
        if not (r['finding_ids'] or r['limitation_ids']):errors.append('Untraced recommendation')
        if not set(r['finding_ids'])<=known:errors.append('Unknown finding in recommendation')
        if not all(evidence.get(i,{}).get('kind')=='limitation' for i in r['limitation_ids']):errors.append('Unknown limitation in recommendation')
    return errors
