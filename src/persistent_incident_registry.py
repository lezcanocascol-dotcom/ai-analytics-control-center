"""SQLite incident records with scenario isolation and append-only human review history."""
import argparse,json,sqlite3
from datetime import datetime,timezone
from pathlib import Path
from incident_registry import ALLOWED
from workflow_state import load,digest

SCHEMA='''CREATE TABLE IF NOT EXISTS incidents(
 scenario TEXT NOT NULL, incident_id TEXT NOT NULL, incident_type TEXT NOT NULL, source TEXT NOT NULL,
 kpi_id TEXT NOT NULL, segment TEXT NOT NULL, severity TEXT NOT NULL, first_detected_at TEXT NOT NULL,
 last_detected_at TEXT NOT NULL, current_status TEXT NOT NULL DEFAULT 'OPEN', reviewer_decision TEXT,
 reviewer_notes TEXT, reviewed_at TEXT, PRIMARY KEY(scenario,incident_id));
CREATE TABLE IF NOT EXISTS sightings(scenario TEXT,incident_id TEXT,run_id TEXT,evidence_reference TEXT,
 PRIMARY KEY(scenario,incident_id,run_id),FOREIGN KEY(scenario,incident_id) REFERENCES incidents(scenario,incident_id));
CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,scenario TEXT,incident_id TEXT,previous_status TEXT,
 current_status TEXT,reviewer TEXT,notes TEXT,changed_at TEXT,
 FOREIGN KEY(scenario,incident_id) REFERENCES incidents(scenario,incident_id));'''


def connect(path):
    Path(path).parent.mkdir(parents=True,exist_ok=True);db=sqlite3.connect(path);db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON');db.executescript(SCHEMA);return db


def ingest(db,scenario,run_id,rows,reference):
    if scenario not in ('production','baseline','incident'):raise ValueError('Unknown scenario')
    rank={'LOW':0,'MEDIUM':1,'HIGH':2,'CRITICAL':3}
    with db:
        db.execute('BEGIN IMMEDIATE')
        for r in rows:
            segment=json.dumps(json.loads(r['segment']) if isinstance(r['segment'],str) else r['segment'],sort_keys=True)
            ident=digest([r['source'],r['kpi_id'],segment,r['direction'],r['first_detection_date']])[:24]
            key=(scenario,ident)
            previous=db.execute('SELECT severity FROM incidents WHERE scenario=? AND incident_id=?',key).fetchone()
            sev=max([r['severity']]+([previous[0]] if previous else []),key=rank.__getitem__)
            db.execute('''INSERT INTO incidents(scenario,incident_id,incident_type,source,kpi_id,segment,severity,first_detected_at,last_detected_at)
            VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(scenario,incident_id) DO UPDATE SET
            severity=excluded.severity,first_detected_at=min(first_detected_at,excluded.first_detected_at),last_detected_at=max(last_detected_at,excluded.last_detected_at)''',
            (*key,r['direction'],r['source'],r['kpi_id'],segment,sev,r['first_detection_date'],r['end_date']))
            db.execute('INSERT OR IGNORE INTO sightings VALUES(?,?,?,?)',(*key,run_id,json.dumps({'path':reference,'key':r['incident_id']})))


def review(db,scenario,ident,state,reviewer,notes):
    if not reviewer.strip() or not notes.strip():raise ValueError('Named human reviewer and notes are required')
    key=scenario,ident; at=datetime.now(timezone.utc).isoformat()
    with db:
        db.execute('BEGIN IMMEDIATE'); row=db.execute('SELECT current_status FROM incidents WHERE scenario=? AND incident_id=?',key).fetchone()
        if row is None or state not in ALLOWED[row[0]]:raise ValueError('Invalid lifecycle transition')
        db.execute('INSERT INTO history(scenario,incident_id,previous_status,current_status,reviewer,notes,changed_at) VALUES(?,?,?,?,?,?,?)',(*key,row[0],state,reviewer,notes,at))
        db.execute('UPDATE incidents SET current_status=?,reviewer_decision=?,reviewer_notes=?,reviewed_at=? WHERE scenario=? AND incident_id=?',(state,state,notes,at,*key))


def view(db,scenario):
    for r in db.execute('SELECT * FROM incidents WHERE scenario=? ORDER BY incident_id',(scenario,)):
        item=dict(r); linked=db.execute('SELECT run_id,evidence_reference FROM sightings WHERE scenario=? AND incident_id=? ORDER BY run_id',(scenario,r['incident_id'])).fetchall()
        item.update(related_run_ids=[x[0] for x in linked],evidence_references=[json.loads(x[1]) for x in linked]);yield item


def main():
    import csv
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('database',type=Path);sub=p.add_subparsers(dest='command',required=True)
    q=sub.add_parser('ingest');q.add_argument('run',type=Path)
    q=sub.add_parser('list');q.add_argument('scenario')
    q=sub.add_parser('history');q.add_argument('scenario');q.add_argument('incident_id')
    q=sub.add_parser('review');q.add_argument('scenario');q.add_argument('incident_id');q.add_argument('state');q.add_argument('--reviewer',required=True);q.add_argument('--notes',required=True)
    a=p.parse_args();db=connect(a.database)
    if a.command=='ingest':
        audit=load(a.run/'audit.json');path=a.run/'detector/incidents.csv'
        with path.open(newline='') as f:ingest(db,audit['scenario'],audit['run_id'],csv.DictReader(f),path.as_posix())
    if a.command=='list':print(json.dumps(list(view(db,a.scenario)),indent=2))
    if a.command=='history':print(json.dumps([dict(x) for x in db.execute('SELECT * FROM history WHERE scenario=? AND incident_id=? ORDER BY id',(a.scenario,a.incident_id))],indent=2))
    if a.command=='review':review(db,a.scenario,a.incident_id,a.state,a.reviewer,a.notes)
    db.close()


if __name__=='__main__':main()
