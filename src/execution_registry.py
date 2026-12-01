"""Filesystem-backed run revisions. Atomic directory reservation prevents duplicate starts."""
from workflow_state import load


def reserve(root,key,reprocess=False):
    family=root/key;family.mkdir(parents=True,exist_ok=True)
    prior=sorted(p for p in family.glob('r[0-9]*') if p.is_dir())
    if prior and not reprocess:return prior[-1],False
    count=int(prior[-1].name[1:])+1 if prior else 1
    p=family/f'r{count:04}'
    try:p.mkdir();return p,True
    except FileExistsError:
        if reprocess:raise ValueError('Another writer reserved this revision; inspect its audit before retrying')
        return p,False
