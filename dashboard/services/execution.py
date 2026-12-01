"""Call the existing workflow with typed parameters; no shell or arbitrary command."""
import importlib,sys,sqlite3
from pathlib import Path
from datetime import date
from .data import SCENARIOS,LOCAL,resolve


def workflow(root,scenario,day,mode,dry,confirmed):
    if scenario not in SCENARIOS or mode not in ('daily','weekly'):raise ValueError('Invalid scenario or reporting mode')
    day=date.fromisoformat(str(day)).isoformat()
    if not confirmed:raise PermissionError('Confirm this local workflow invocation first')
    sys.path.insert(0,str(root/'src')) if str(root/'src') not in sys.path else None
    run=importlib.import_module('workflow_orchestrator').start
    output=resolve(root,LOCAL+'/workflow')
    if dry:return run(root,scenario,day,mode,'Europe/Madrid',dry=True,output=output)
    # The transaction is released by SQLite on process exit; it is not an expiring lock.
    output.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(output/'workflow_lock.sqlite3',timeout=0)
    try:
        try:db.execute('BEGIN EXCLUSIVE')
        except sqlite3.OperationalError as e:raise RuntimeError('Another workflow invocation is active') from e
        return run(root,scenario,day,mode,'Europe/Madrid',output=output)
    finally:db.close()
