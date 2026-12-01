"""Read only known local artifacts; model text is never executed."""
import json,os,sqlite3
from contextlib import closing
from pathlib import Path
import pandas as pd
import streamlit as st

ROOT=Path(__file__).resolve().parents[2]
DASH='data/processed/phase08/dashboard'
REG='data/processed/phase08/incident_registry.sqlite3'
LOCAL='reports/dashboard_local'
PAGES=('Executive Overview','Data Quality Monitor','Marketing & Business Performance','Anomaly Detection Center','AI Business Insights','System Performance','Workflow Control')
SCENARIOS=('production','baseline','incident')


def resolve(root,rel):
    p=(root/rel).resolve()
    if not p.is_relative_to(root.resolve()):raise ValueError('Artifact outside the project')
    return p


@st.cache_data(show_spinner=False,max_entries=40)
def read_cached(path,stamp,size,kind,columns):
    p=Path(path)
    if kind=='csv':return pd.read_csv(p,usecols=list(columns) if columns else None,low_memory=False)
    return json.loads(p.read_text(encoding='utf-8'))


def read(root,rel,kind='json',columns=()):
    path=resolve(root,rel);s=path.stat();return read_cached(str(path),s.st_mtime_ns,s.st_size,kind,tuple(columns))


def read_text(root,rel):return resolve(root,rel).read_text(encoding='utf-8')


def optional(root,rel,kind='json',columns=()):
    try:return read(root,rel,kind,columns)
    except FileNotFoundError:return pd.DataFrame() if kind=='csv' else None


def catalog(root=ROOT):
    c=read(root,f'{DASH}/availability_catalog.json')
    if c['schema_version']!=1:raise ValueError('Unsupported dashboard contract')
    return c


def run_list(root=ROOT):
    rows={}
    for key in 'ABCDF':
        x=optional(root,f'reports/workflow_demo/{key}.json')
        if x:
            audit=read(root,Path(x['folder'])/'audit.json');rows[audit['run_id']]=dict(audit,path=x['folder'],origin='archived')
    wd=resolve(root,LOCAL+'/workflow')
    if wd.exists():
        for p in wd.glob('*/r[0-9]*/audit.json'):
            try:r=read(root,p.relative_to(root))
            except (OSError,ValueError):continue
            if r.get('scenario') in SCENARIOS and r.get('run_id'):rows[r['run_id']]=dict(r,path=str(p.parent.relative_to(root)),origin='local')
    contract={x['run_id'] for x in catalog(root)['runs']}
    if not contract<=set(rows):raise ValueError('An archived run listed in the contract is missing')
    return sorted(rows.values(),key=lambda x:(x['analysis_date'],x['completed_at'] or '',x['run_id']),reverse=True)


def runfile(root,run,name,kind='json',cols=()):return optional(root,Path(run['path'])/name,kind,cols)


def active_runs(runs,scenario,day=None):
    if scenario not in SCENARIOS:raise ValueError('Unknown scenario')
    return [r for r in runs if r['scenario']==scenario and (day is None or r['analysis_date']==day)]


def authorized_trend(frame,kpi,scope,start=None,end=None):
    if frame.empty:return frame
    f=frame.loc[frame.kpi_id.eq(kpi)&frame.scope.eq(scope)].copy()
    if start:f=f.loc[f.period_end.ge(str(start))]
    if end:f=f.loc[f.period_end.le(str(end))]
    if f.period_end.duplicated().any():raise ValueError('Ambiguous KPI grain')
    f.loc[f.status.ne('AVAILABLE'),'value']=None
    return f.sort_values('period_end')


def exact_slice(frame,filters):
    f=frame
    for k,v in filters.items():
        if v is not None and k in f.columns:f=f.loc[f[k].eq(v)]
    return f


def sqlite_read(path):
    if not path.is_file():raise FileNotFoundError(path)
    db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row;return db


def episode_rows(root,run,path=None,severity=None,status=None):
    path=path or resolve(root,REG)
    with closing(sqlite_read(path)) as db:
        q='''SELECT i.*, s.evidence_reference FROM incidents i JOIN sightings s ON i.scenario=s.scenario AND i.incident_id=s.incident_id
        WHERE i.scenario=? AND s.run_id=?''';params=[run['scenario'],run['run_id']]
        if severity:q+=' AND i.severity=?';params.append(severity)
        if status:q+=' AND i.current_status=?';params.append(status)
        return [dict(x) for x in db.execute(q+' ORDER BY i.last_detected_at DESC,i.incident_id',params)]


def episode_history(path,scenario,id):
    with closing(sqlite_read(path)) as db:
        return [dict(x) for x in db.execute('SELECT * FROM history WHERE scenario=? AND incident_id=? ORDER BY id',(scenario,id))]


def accepted_ai(root,run):
    for v in reversed(run.get('ai_attempts',[])):
        if v['state']=='ACCEPTED_DRAFT' and not v.get('simulation_fixture'):
            report=runfile(root,run,f'ai_attempts/attempt_{v["ordinal"]:02}/release/deliverables/report.json')
            if report and report.get('ai'):return report['ai'],v
    return None,None


def phase06_ai(root,scenario):
    path=f'data/processed/ai_interpretation/{scenario}'
    v=optional(root,f'{path}/validation_result.json')
    if v and v['status']=='PASSED_AUTOMATED_HUMAN_REVIEW_REQUIRED':
        return (read(root,f'{path}/original_model_response.json'),read(root,f'{path}/evidence_package.json'),v)
    return None,None,None
