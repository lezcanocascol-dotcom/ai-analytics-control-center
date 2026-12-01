"""Group related consecutive candidates and keep every critical episode visible."""
from collections import defaultdict
from datetime import date
import math
from anomaly_consolidation import identity


def priority(relative,impact,profile,volume,score,persistence,settings):
    w=settings['weights']
    parts=dict(impact=min(1,impact/(profile['impact_floor']*settings['impact_cap_multiple'])),
        magnitude=min(1,abs(relative)/settings['relative_cap']),volume=min(1,volume/settings['volume_cap_multiple']),
        evidence=min(1,abs(score)/settings['evidence_cap']),persistence=min(1,persistence),
        relevance=min(1,profile['weight']/1.5))
    return round(sum(w[k]*v for k,v in parts.items()),6)


def consolidate(rows,settings,version):
    # Same source and segment is an episode; adjacent days and corroborating KPIs stay linked.
    packed=defaultdict(list)
    for r in rows:packed[(r['source'],r['segment'])].append(r)
    incidents=[]
    for key,rs in sorted(packed.items()):
        groups=[]
        for row in sorted(rs,key=lambda r:(r['date'],r['candidate_id'])):
            d=date.fromisoformat(row['date'])
            if not groups or (d-date.fromisoformat(groups[-1][-1]['date'])).days>settings['episode_gap_days']:
                groups.append([])
            groups[-1].append(row)
        for group in groups:
            start=group[0]['date']; end=group[-1]['date']; best=max(group,key=lambda r:r['priority'])
            ident=identity(version,*key,start)
            for row in group:row['incident_id']=ident
            level=next(k for k in ('CRITICAL','HIGH','MEDIUM','LOW') if any(r['severity']==k for r in group))
            incidents.append(dict(incident_id=ident,source=key[0],segment=key[1],date=start,end_date=end,
                                  severity=level,priority=best['priority'],lead_kpi=best['kpi_id'],
                                  candidate_count=len(group),kpis=';'.join(sorted({r['kpi_id'] for r in group}))))
    return incidents


def queue(incidents,settings):
    by=defaultdict(list)
    for i in incidents:by[i['date']].append(i)
    result=[]
    for day,rows in sorted(by.items()):
        ranked=sorted(rows,key=lambda i:(i['severity']!='CRITICAL',-i['priority'],i['incident_id']))
        critical=sum(i['severity']=='CRITICAL' for i in ranked)
        reserved=max(0,settings['review_per_day']-critical)
        for i in ranked:
            if i['severity']=='CRITICAL':
                result.append(dict(i,queue_reason='mandatory critical review'))
            elif i['priority']>=settings['actionable_floor'] and reserved:
                reserved-=1; result.append(dict(i,queue_reason='priority and materiality'))
    return result
