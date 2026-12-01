"""Persist untouched response attempts and bound retries, with no network calls."""
import hashlib
from pathlib import Path
from ai_analysis_validator import validate
from workflow_state import load,put


def attempts(folder):return [load(p) for p in sorted(folder.glob('attempt_*/validation.json'))]


def submit(folder,raw,packet,schema,max_retries,*,fixture=False,access_error=False):
    history=attempts(folder)
    if len(history)>=1+max_retries or any(r['state']=='ACCEPTED_DRAFT' for r in history):raise ValueError('No more attempts permitted')
    slot=folder/f'attempt_{len(history)+1:02}';slot.mkdir(parents=True)
    (slot/'original_response.txt').write_bytes(raw)
    try:
        verdict=validate(raw.decode('utf-8'),packet,schema)
    except UnicodeError:
        verdict=dict(status='PENDING_REVIEW',errors=['Invalid UTF-8 response'])
    if access_error:verdict=dict(status='PENDING_REVIEW',errors=['Nod evidence access or execution failure'])
    passed=verdict['status']=='PASSED_AUTOMATED_HUMAN_REVIEW_REQUIRED'
    state='ACCEPTED_DRAFT' if passed else 'FALLBACK' if len(history)>=max_retries else 'RETRY_AVAILABLE'
    verdict.update(ordinal=len(history)+1,state=state,simulation_fixture=fixture,response_sha256=hashlib.sha256(raw).hexdigest())
    put(slot/'validation.json',verdict)
    if state=='RETRY_AVAILABLE':
        (slot/'retry_instructions.md').write_text('# Retry\n\nGenerate a new JSON response from the same authorized handoff. Do not repair or round values. Copy the complete IDs, disclosures, and incident investigations. Return only compact JSON.\n\n'+'\n'.join('- '+e for e in verdict['errors'])+'\n',encoding='utf-8')
    return verdict
