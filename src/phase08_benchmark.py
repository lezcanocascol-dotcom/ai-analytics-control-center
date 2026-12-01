"""Measure fresh child processes and idempotent replay separately."""
import argparse, json, os, platform, resource, shutil, statistics, subprocess, sys, tempfile
from pathlib import Path
from time import perf_counter
from workflow_state import load,put
from generate_data import generate
from evidence_builder import ROOT


def execute(root,out,scenario,date,mode,repeat):
    start=perf_counter()
    p=subprocess.run([sys.executable,str(ROOT/'src/phase08_benchmark.py'),'worker',str(root),str(out),scenario,date,mode],capture_output=True,text=True)
    if p.returncode: return dict(scenario=scenario,mode=mode,trial=repeat,status='FAILED',error=p.stderr[-2000:] or p.stdout[-2000:],wall_seconds=perf_counter()-start)
    result=json.loads(p.stdout);result.update(trial=repeat,wall_seconds=round(perf_counter()-start,5),scenario=scenario,mode=mode);return result


def worker(root,out,scenario,day,mode):
    from workflow_orchestrator import start
    r=start(root,scenario,day,mode,'Europe/Madrid',output=out)
    a=load(Path(r['folder'])/'audit.json')
    print(json.dumps(dict(status=r['status'],run_id=r['run_id'],ai_validation_status=a['ai_validation_status'],input_rows=sum(x or 0 for x in a['input_records'].values()),
        processed_rows=sum(a['processed_records'].values()),stages={x['step']:x['seconds'] for x in a['executed_steps']},engine_seconds=a['execution_time'],
        peak_rss_mib=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,3),errors=a['errors'],input_hash=a['input_data_hash'])))


def stats(values):
    return dict(n=len(values),mean=statistics.mean(values),median=statistics.median(values),minimum=min(values),maximum=max(values),sample_sd=statistics.stdev(values) if len(values)>1 else None)


def benchmark():
    rows=[]
    for name,mode,day in [('baseline','daily','2026-03-31'),('baseline','weekly','2026-03-29')]:
        with tempfile.TemporaryDirectory() as d:
            for i in range(5):
                rows.append(execute(ROOT,Path(d)/str(i),name,day,mode,i+1)); print(mode,i+1,rows[-1]['status'],flush=True)
            rows.append(execute(ROOT,Path(d)/'4',name,day,mode,'replay'))
    summary={}
    for mode in ('daily','weekly'):
        f=[r for r in rows if r['mode']==mode and r['status']=='SUCCESS']; summary[mode]={}
        if f:
            for k in ('wall_seconds','engine_seconds','peak_rss_mib'):summary[mode][k]=stats([r[k] for r in f])
            for k in f[0]['stages']:summary[mode][k]=stats([r['stages'][k] for r in f])
    put(ROOT/'logs/benchmark_run.json',dict(environment=dict(python=sys.version,platform=platform.platform(),cpu_visible=os.cpu_count(),cpu_affinity=len(os.sched_getaffinity(0)),cgroup_cpu_max=Path('/sys/fs/cgroup/cpu.max').read_text().strip() if Path('/sys/fs/cgroup/cpu.max').exists() else None),trials=rows,summary=summary))


def scalability(targets=None):
    rows=[]
    for target,days,seed in [(10000,25,883),(50000,37,887),(100000,62,907),(211000,90,911),(500000,150,919)]:
        if targets and target not in targets:continue
        from datetime import date,timedelta
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'project';root.mkdir()
            for name in ('config','src','logs','agent','docs'):shutil.copytree(ROOT/name,root/name,ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)
            cfg=load(root/'config/data_generation_config.json');cfg.update(seed=seed,days=days,anomaly_offsets={})
            if target==10000:cfg.update(countries=cfg['countries'][:3],campaigns_per_channel=2,landing_pages=cfg['landing_pages'][:2])
            if target==50000:cfg.update(countries=cfg['countries'][:3])
            if target==100000:cfg.update(countries=cfg['countries'][:4])
            if target==500000:cfg.update(campaigns_per_channel=5)
            put(root/'config/data_generation_config.json',cfg)
            try:
                generate(root,cfg)
                end=(date.fromisoformat(cfg['start_date'])+timedelta(days=days-1)).isoformat()
                r=execute(root,Path(d)/'runs','baseline',end,'daily',1)
                r['rows_per_second']=r['processed_rows']/r['wall_seconds'] if r.get('processed_rows') else None
            except Exception as e:r=dict(status='FAILED',error=f'{type(e).__name__}: {e}')
            r.update(target=target,seed=seed,design=dict(days=days,countries=cfg['countries'],campaigns_per_channel=cfg['campaigns_per_channel'],landing_pages=cfg['landing_pages'])); rows.append(r);print(target,r.get('input_rows'),r['status'],flush=True)
        path=ROOT/'logs/scalability_results.json'
        existing=load(path) if targets and path.exists() else []
        new={x['target']:x for x in existing}; new.update({x['target']:x for x in rows});put(path,[new[k] for k in sorted(new)])


if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='worker':worker(Path(sys.argv[2]),Path(sys.argv[3]),*sys.argv[4:])
    elif mode=='benchmark':benchmark()
    elif mode=='scale':scalability({int(x) for x in sys.argv[2:]})
    else:raise SystemExit('benchmark or scale')
