"""Consolidate only directional streams; link overlapping hierarchy without double counting."""
from collections import defaultdict
from datetime import date
import json
from anomaly_consolidation import identity
from incident_prioritization import queue

RANK={'global':0,'source':1,'channel':2,'campaign':3,'segment':4}


def consolidate(rows,settings,version):
    groups=defaultdict(list)
    for r in rows:groups[(r['source'],r['kpi_id'],r['segment'],r['direction'])].append(r)
    incidents=[]
    for key,stream in sorted(groups.items()):
        windows=[]
        for row in sorted(stream,key=lambda r:r['date']):
            if not windows or (date.fromisoformat(row['date'])-date.fromisoformat(windows[-1][-1]['date'])).days>settings['episode_gap_days']:
                windows.append([])
            windows[-1].append(row)
        for window in windows:
            first,last=window[0]['date'],window[-1]['date']
            ident=identity(version,*key,first)
            for row in window:row['incident_id']=ident
            level=window[0]['level']; high=max(window,key=lambda r:r['priority'])
            incidents.append(dict(incident_id=ident,source=key[0],kpi_id=key[1],segment=key[2],direction=key[3],level=level,
                channel=window[0].get('channel',''),date=first,end_date=last,first_detection_date=first,
                duration_days=(date.fromisoformat(last)-date.fromisoformat(first)).days+1,
                peak_deviation=max(abs(r['relative_change']) for r in window),cumulative_impact=sum(r['impact_proxy'] for r in window),
                impact_unit=high['impact_unit'],severity='CRITICAL' if any(r['severity']=='CRITICAL' for r in window) else high['severity'],
                priority=high['priority'],candidate_count=len(window),status='OPEN' if last==settings['through_date'] else 'ENDED_IN_RUN',
                parent_incident_id=''))
    search=defaultdict(list)
    for x in incidents:
        search[(x['kpi_id'],x['direction'])].append(x)
    for family in search.values():
        for child in family:
            seg=json.loads(child['segment'])
            def related(parent):
                if parent is child or RANK[parent['level']]>=RANK[child['level']]:return False
                if child['source'] not in parent['source'].split('+') and parent['source']!=child['source']:return False
                if parent['date']>child['end_date'] or child['date']>parent['end_date']:return False
                query=json.loads(parent['segment'])
                return all((child['channel'] if k=='channel' else seg.get(k))==v for k,v in query.items())
            parents=[x for x in family if related(x)]
            if parents:child['parent_incident_id']=max(parents,key=lambda x:(RANK[x['level']],x['priority']))['incident_id']
    for row in incidents:
        row['attributable_impact']=None if row['parent_incident_id'] else row['cumulative_impact']
    roots=[r for r in incidents if not r['parent_incident_id'] or r['severity']=='CRITICAL']
    return incidents,queue(roots,dict(review_per_day=settings['review_per_day'],actionable_floor=settings['actionable_floor']))
