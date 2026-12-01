"""Stage a truncated source dataset; previous phase artifacts are read-only."""
import csv,hashlib,shutil
from datetime import date
from pathlib import Path
import pandas as pd
from data_quality_engine import REFERENCE, run as quality, csv_out, ISSUE_FIELDS
from workflow_state import put,load,digest
from kpi_engine import build_scenario
from kpi_availability import authorize

FIELDS={'ga4_daily':'date','google_ads_daily':'date','meta_ads_daily':'date','crm_subscriptions':'transaction_date'}


def plan(root,scenario,cutoff):
    base=root/'data/processed/hybrid/holdout/inputs' if scenario=='incident' else root/'data'
    mode='raw' if scenario=='production' else 'clean'; paths={s:base/mode/f'{s}.csv' for s in FIELDS}
    refs={s:base/'reference'/f'{s}.csv' for s in REFERENCE}
    model=base/'data_generation_config.json' if scenario=='incident' else root/'config/data_generation_config.json'
    for f in [*refs.values(),model]:
        if not f.is_file():raise FileNotFoundError(f)
    calendar=pd.read_csv(refs['dim_date'],dtype=str).date.tolist()
    if cutoff not in calendar:raise ValueError('Analysis date is outside the fixture calendar')
    for s,path in paths.items():
        if path.is_file():
            with path.open(encoding='utf-8-sig',newline='') as f:
                if FIELDS[s] not in next(csv.reader(f),[]):raise ValueError(f'{s} has no safe cutoff field')
    hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None for p in [*paths.values(),*refs.values(),model]}
    return paths,refs,model,mode,digest(hashes),hashes


def stage(root,tmp,inputs,cutoff):
    paths,refs,model,mode,_,hashes=inputs
    for p in ('raw','clean','reference'):(tmp/'data'/p).mkdir(parents=True,exist_ok=True)
    (tmp/'config').mkdir();(tmp/'logs').mkdir();(tmp/'src').mkdir()
    for f in (root/'src').glob('*.py'):shutil.copyfile(f,tmp/'src'/f.name)
    for f in (root/'config').glob('*.json'):shutil.copyfile(f,tmp/'config'/f.name)
    shutil.copyfile(model,tmp/'config/data_generation_config.json')
    for name,p in refs.items():
        target=tmp/'data/reference'/p.name
        if name=='dim_date':
            df=pd.read_csv(p,dtype=str,keep_default_na=False);df.loc[df.date.le(cutoff)].to_csv(target,index=False,lineterminator='\n')
        else:shutil.copyfile(p,target)
    for s,p in paths.items():
        if not p.is_file():continue
        target=tmp/'data'/mode/p.name
        with p.open(encoding='utf-8-sig',newline='') as fin,target.open('w',encoding='utf-8',newline='') as fout:
            reader=csv.DictReader(fin); writer=csv.DictWriter(fout,fieldnames=reader.fieldnames,lineterminator='\n');writer.writeheader()
            for row in reader:
                try:d=date.fromisoformat(row[FIELDS[s]]).isoformat()
                except (ValueError,TypeError):d=None
                # In a backtest an undated/malformed record cannot be assigned to the past.
                if d is None:raise ValueError(f'{s}: cannot safely position a malformed date in a backtest')
                if d<=cutoff:writer.writerow(row)
    for path,sha in hashes.items():
        src=root/path
        if (hashlib.sha256(src.read_bytes()).hexdigest() if src.is_file() else None)!=sha:raise ValueError('Inputs changed during staging')


def quality_stage(tmp,mode,folder):
    report,issues,corrections,scoring,outputs=quality(tmp,input_dir=tmp/'data'/mode,write=False)
    put(tmp/'logs/data_quality_run.json',report)
    csv_out(pd.DataFrame(issues,columns=ISSUE_FIELDS),tmp/'logs/data_quality_issues.csv')
    for s,(valid,_) in outputs.items():csv_out(valid,tmp/'data/processed/validated'/f'{s}.csv')
    put(folder/'quality_manifest.json',report)
    shutil.copyfile(tmp/'logs/data_quality_issues.csv',folder/'quality_issues.csv')
    return report,issues
