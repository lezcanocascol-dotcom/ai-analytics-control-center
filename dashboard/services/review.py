"""All writes are confined to an explicitly created independent SQLite copy."""
from contextlib import closing
from datetime import datetime,timezone
import sqlite3,os,uuid
from .data import resolve,REG,LOCAL,sqlite_read

ALLOWED={'OPEN':{'UNDER_REVIEW'},'REOPENED':{'UNDER_REVIEW'},'UNDER_REVIEW':{'RESOLVED','DISMISSED_BY_REVIEWER'},'RESOLVED':{'REOPENED'},'DISMISSED_BY_REVIEWER':{'REOPENED'}}


def review_path(root):return resolve(root,LOCAL+'/review_sandbox.sqlite3')


def create_copy(root,confirmed):
    if not confirmed:raise PermissionError('Explicit confirmation required')
    target=review_path(root);target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():return target
    tmp=target.with_name(uuid.uuid4().hex+'.sqlite3')
    try:
        with closing(sqlite_read(resolve(root,REG))) as src,closing(sqlite3.connect(tmp)) as dst:src.backup(dst)
        try:os.link(tmp,target)
        except FileExistsError:pass
    finally:tmp.unlink(missing_ok=True)
    return target


def apply(root,scenario,incident,action,reviewer,notes,confirmed,readonly=True):
    if readonly or not confirmed:raise PermissionError('Sandbox mode and explicit confirmation are required')
    if not reviewer.strip() or not notes.strip():raise ValueError('Reviewer and note are required')
    target=review_path(root)
    if not target.is_file() or os.path.samefile(target,resolve(root,REG)):raise PermissionError('Independent sandbox not available')
    with closing(sqlite3.connect(target)) as db,db:
        db.execute('PRAGMA foreign_keys=ON');db.execute('BEGIN IMMEDIATE');key=(scenario,incident)
        r=db.execute('SELECT current_status FROM incidents WHERE scenario=? AND incident_id=?',key).fetchone()
        if r is None:raise ValueError('Incident not found for this scenario')
        old=r[0]; at=datetime.now(timezone.utc).isoformat();states={'Mark as under review':'UNDER_REVIEW','Dismiss incident':'DISMISSED_BY_REVIEWER','Resolve incident':'RESOLVED','Reopen incident':'REOPENED'}
        db.execute('CREATE TABLE IF NOT EXISTS dashboard_review_events (id INTEGER PRIMARY KEY, scenario TEXT NOT NULL,incident_id TEXT NOT NULL,action TEXT NOT NULL,previous_status TEXT NOT NULL,current_status TEXT NOT NULL,reviewer TEXT NOT NULL,notes TEXT NOT NULL,reviewed_at TEXT NOT NULL,FOREIGN KEY(scenario,incident_id) REFERENCES incidents(scenario,incident_id))')
        if action in states:
            new=states[action];decision=new
            if new not in ALLOWED[old]:raise ValueError('Invalid lifecycle transition')
            db.execute('INSERT INTO history(scenario,incident_id,previous_status,current_status,reviewer,notes,changed_at) VALUES(?,?,?,?,?,?,?)',(*key,old,new,reviewer,notes,at))
        elif action=='Confirm incident':
            if old!='UNDER_REVIEW':raise ValueError('Start human review before confirming')
            new=old;decision='CONFIRMED_BY_REVIEWER'
        elif action=='Add reviewer notes':new=old;decision=None
        else:raise ValueError('Unknown reviewed action')
        db.execute('INSERT INTO dashboard_review_events(scenario,incident_id,action,previous_status,current_status,reviewer,notes,reviewed_at) VALUES(?,?,?,?,?,?,?,?)',(*key,action,old,new,reviewer,notes,at))
        db.execute('UPDATE incidents SET current_status=?,reviewer_decision=COALESCE(?,reviewer_decision), reviewer_notes=?,reviewed_at=? WHERE scenario=? AND incident_id=?',(new,decision,notes,at,*key))
        return new


def events(root,scenario,incident):
    p=review_path(root)
    if not p.is_file():return []
    with closing(sqlite_read(p)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='dashboard_review_events'").fetchone():return []
        return [dict(x) for x in db.execute('SELECT * FROM dashboard_review_events WHERE scenario=? AND incident_id=? ORDER BY id',(scenario,incident))]
