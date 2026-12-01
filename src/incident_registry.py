"""Human-owned lifecycle; absence is never a resolution signal."""
from workflow_state import digest,load,put,now

ALLOWED={'OPEN':{'UNDER_REVIEW'},'REOPENED':{'UNDER_REVIEW'},'UNDER_REVIEW':{'RESOLVED','DISMISSED_BY_REVIEWER'},
         'RESOLVED':{'REOPENED'},'DISMISSED_BY_REVIEWER':{'REOPENED'}}


def observe(db,rows,scenario,run_ref):
    for r in rows:
        key=digest([scenario,r['incident_id']])[:20]
        ref={'run':run_ref,'incident_id':r['incident_id'],'key':'detector/incidents.csv'}
        item=db.setdefault(key,dict(status='OPEN',scenario=scenario,first_detection_date=r['first_detection_date'],latest_detection_date=r['end_date'],
              incident_id=r['incident_id'],source=r['source'],kpi_id=r['kpi_id'],severity=r['severity'],related_evidence=[],reviewer_decision=None,resolution_notes=None,history=[]))
        item['latest_detection_date']=max(item['latest_detection_date'],r['end_date'])
        item['first_detection_date']=min(item['first_detection_date'],r['first_detection_date'])
        order={'LOW':0,'MEDIUM':1,'HIGH':2,'CRITICAL':3}
        if order.get(r['severity'],0)>order.get(item['severity'],0):item['severity']=r['severity']
        if ref not in item['related_evidence']:item['related_evidence'].append(ref)
    return db


def decide(item,state,reviewer,notes,timezone):
    if not reviewer.strip() or not notes.strip() or state not in ALLOWED[item['status']]:raise ValueError('Invalid human transition or missing reviewer/notes')
    item['history'].append(dict(previous=item['status'],state=state,reviewer=reviewer,notes=notes,at=now(timezone)))
    item.update(status=state,reviewer_decision={'reviewer':reviewer,'decision':state},resolution_notes=notes)
