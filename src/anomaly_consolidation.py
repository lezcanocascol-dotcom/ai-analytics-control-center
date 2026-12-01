"""Stable IDs and non-destructive incident grouping."""
from collections import defaultdict
import hashlib
import json


def identity(*parts):
    return hashlib.sha256(json.dumps(parts,sort_keys=True,default=str).encode()).hexdigest()[:20]


def attach_ids(row,cfg):
    for id_field,config_field in [('alert_id','alert_keys'),('incident_id','incident_keys')]:
        row[id_field]=identity(*[row[k] for k in cfg[config_field]])
    return row


def incidents(alerts):
    grouped=defaultdict(list)
    for alert in alerts:
        grouped[alert['incident_id']].append(alert)
    result=[]
    for key,rows in grouped.items():
        highest=max(rows,key=lambda a:a['business_impact'])
        result.append(dict(run_id=highest['run_id'],scenario=highest['scenario'],incident_id=key,date=highest['date'],
            source=highest['source'],segment=highest['segment'],severity=highest['severity'],
            alert_count=len(rows),kpis='; '.join(sorted({a['kpi_id'] for a in rows})),
            alert_ids='; '.join(a['alert_id'] for a in rows),status='OPEN'))
    return result
