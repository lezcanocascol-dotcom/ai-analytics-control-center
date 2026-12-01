"""Export local dashboard contracts; does not launch a dashboard."""
import csv,json
from pathlib import Path
from evidence_builder import ROOT
from persistent_incident_registry import connect,ingest,view
from workflow_state import load,put


def export(root=ROOT):
    base=root/'data/processed/phase08'; dest=base/'dashboard';dest.mkdir(parents=True,exist_ok=True)
    db=connect(base/'incident_registry.sqlite3'); names=['executive_overview','data_quality_monitor','marketing_business_performance','anomaly_detection_center','ai_business_insights','system_performance']
    data={n:[] for n in names};groups=[]
    for key in 'ABCDF':
        ref=load(root/f'reports/workflow_demo/{key}.json');folder=root/ref['folder']; audit=load(folder/'audit.json')
        meta={k:audit[k] for k in ('analysis_date','scenario','run_id','reporting_mode')}; groups.append(meta)
        scored=load(folder/'scorecard.json'); report=load(folder/'deliverables/report.json')
        data[names[0]].append(dict(meta,data_status=audit['execution_status'],release_status=audit['release_status'],critical_count=report['critical_count'],summary=report['executive_summary']))
        for source,state in audit['source_availability'].items():
            data[names[1]].append(dict(meta,source=source,state=state,input_rows=audit['input_records'][source],processed_rows=audit['processed_records'][source],issues=[x for x in report['quality'] if x['source']==source]))
        data[names[2]] += [dict(meta,**r,source=None if r['scope']=='ALL' else r['scope'],country=None,campaign=None,device=None,channel=None) for r in scored]
        ref=(folder/'detector/incidents.csv').relative_to(root)
        with (root/ref).open(newline='') as f:ingest(db,meta['scenario'],meta['run_id'],csv.DictReader(f),str(ref))
        for r in audit['ai_attempts']:data[names[4]].append(dict(meta,**r))
        data[names[5]] += [dict(meta,**s) for s in audit['executed_steps']]
    for scenario in ('production','baseline','incident'):
        for r in view(db,scenario):
            obj=json.loads(r['segment']);data[names[3]].append(dict(r,channel=obj.get('channel'),campaign=obj.get('campaign'),country=obj.get('country'),device=obj.get('device')))
    db.close()
    for n in names:put(dest/f'{n}.json',data[n])
    put(dest/'availability_catalog.json',dict(schema_version=1,dimensions=['analysis_date','scenario','source','channel','campaign','country','device','kpi_id','severity','current_status','run_id'],runs=groups,
           availability=[{k:r[k] for k in ('scenario','analysis_date','run_id','kpi_id','scope','status','reason')} for r in data[names[2]]],
           notes=['Null dimension means not exposed at that grain; no imputations.','incident is experimental evaluation data; never combine scenario totals.']))


if __name__=='__main__':export()
