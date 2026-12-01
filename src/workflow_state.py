"""Atomic local audit persistence and orthogonal data and release states."""
from datetime import datetime
import hashlib,json,os,tempfile
from pathlib import Path
from time import perf_counter
from zoneinfo import ZoneInfo


def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def put(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=p.parent,delete=False) as f:
        f.write(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2)+'\n');name=f.name
    os.replace(name,p)
def now(zone):return datetime.now(ZoneInfo(zone)).isoformat()


class Tracker:
    def __init__(self,audit,path):self.audit=audit;self.path=path
    def step(self,name,fn,*args):
        start=perf_counter(); record={'step':name};self.audit['executed_steps'].append(record)
        try:
            out=fn(*args);record['status']='SUCCESS';return out
        except Exception as e:
            record['status']='FAILED';self.audit['errors'].append(f'{name}: {type(e).__name__}: {e}');raise
        finally:
            record['seconds']=round(perf_counter()-start,6);put(self.path,self.audit)
