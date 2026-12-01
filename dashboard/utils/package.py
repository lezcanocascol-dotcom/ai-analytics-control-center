"""Build full and preview deliverables from existing local project artifacts."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from hashlib import sha256
import json,shutil

ROOT=Path(__file__).resolve().parents[2];OUT=ROOT.parent/'outputs';BASE=ROOT.name


def files(path,suffixes=None):
    p=ROOT/path
    return {f.relative_to(ROOT).as_posix() for f in p.rglob('*') if f.is_file() and not f.is_symlink() and '__pycache__' not in f.parts and (suffixes is None or f.suffix in suffixes)}


def digest(p):
    with p.open('rb') as f:return sha256_file(f)


def sha256_file(f):
    h=sha256()
    for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def build_zip(path,names,dirs=()):
    assert all(not set(Path(f).parts)&{'.venv','__pycache__','.pytest_cache','.env'} for f in names)
    with ZipFile(path,'w',ZIP_DEFLATED) as z:
        for d in sorted(dirs):z.write(ROOT.parent/d,d)
        for f in sorted(names):z.write(ROOT/f,f'{BASE}/{f}')
    with ZipFile(path) as z:assert z.testzip() is None


def main():
    old=OUT/'ai-data-analyst-agent-nod-phase-08.zip';full=OUT/'ai-data-analyst-agent-nod-phase-09.zip';preview=OUT/'ai-analytics-control-center-github-preview.zip'
    new=files('dashboard',{'.py','.json'})|files('screenshots/09_interactive_dashboard',{'.md'})|files('assets/github/dashboard',{'.md'})
    new|=set('requirements-dashboard.txt .streamlit/config.toml tests/test_dashboard_phase09.py logs/phase09_dependencies_before.txt logs/phase09_streamlit_install.txt logs/phase09_pip_check.txt logs/pytest_phase09.txt logs/dashboard_http_health_phase09.txt logs/dashboard_server_phase09.txt logs/dashboard_workflow_phase09.json assets/architecture/dashboard_architecture.png assets/architecture/dashboard_architecture.svg assets/github/dashboard_overview.png assets/github/dashboard_overview.svg'.split())
    new|={p.relative_to(ROOT).as_posix() for p in (ROOT/'docs').glob('dashboard_*.md')}
    native=set()
    for key in 'ABCDF':
        run=json.loads((ROOT/f'reports/workflow_demo/{key}.json').read_text())['folder']
        for name in ('fact_marketing_daily.csv','fact_digital_analytics_daily.csv','fact_business_daily.csv'):
            rel=f'{run}/kpis/{name}'
            if (ROOT/rel).is_file():native.add(rel)
    with ZipFile(old) as z:
        oldfiles={n.split('/',1)[1] for n in z.namelist() if not n.endswith('/')};dirs={n for n in z.namelist() if n.endswith('/')}
        allowed={'README.md','docs/development_log.md','docs/visual_assets_inventory.md'}
        for f in oldfiles-allowed:assert z.read(f'{BASE}/{f}')==(ROOT/f).read_bytes(),f
    build_zip(full,oldfiles|new|native,dirs)
    selected=new|native|files('src',{'.py'})|files('config',{'.json'})|files('docs',{'.md'})|files('agent',{'.md','.json'})|files('tests',{'.py'})
    selected|=files('data/raw',{'.csv'})|files('data/clean',{'.csv'})|files('data/reference',{'.csv'})|files('data/processed/hybrid/holdout/inputs/clean',{'.csv'})|files('data/processed/hybrid/holdout/inputs/reference',{'.csv'})
    selected|=files('data/processed/phase08/dashboard',{'.json'})|files('data/processed/ai_interpretation',{'.json','.md'})|files('reports/workflow_demo',{'.json'})
    selected|=set('requirements.txt README.md .gitignore data/processed/hybrid/holdout/inputs/data_generation_config.json data/processed/hybrid/holdout/metrics.csv data/processed/phase08/incident_registry.sqlite3 logs/data_quality_run.json logs/data_quality_corrections.csv reports/data_quality_scores.csv logs/ai_reliability_results.json logs/benchmark_run.json logs/scalability_results.json logs/pytest_phase08.txt logs/detector_v3_frozen.json logs/detector_v2_frozen.json logs/anomaly_detector_frozen.sha256 logs/hybrid_calibration_selection.json assets/architecture/workflow_orchestration.png assets/infographics/scalability_benchmark.png assets/branding/visual_identity.md'.split())
    for key in 'ABCDF':
        run=json.loads((ROOT/f'reports/workflow_demo/{key}.json').read_text())['folder']
        selected|={f for f in oldfiles if f.startswith(run+'/') and (Path(f).suffix in ('.md','.json','.html') or '/kpis/' in f or '/detector/' in f or f.endswith('quality_issues.csv'))}
    build_zip(preview,selected)
    parts=[]
    with full.open('rb') as src:
        for i in (1,2):
            p=OUT/f'{full.name}.part{i:02d}';parts.append(p)
            with p.open('wb') as dst:
                for _ in range(60 if i==1 else 120):
                    block=src.read(1024*1024)
                    if not block:break
                    dst.write(block)
        assert not src.read(1)
    h=sha256()
    for p in parts:
        with p.open('rb') as f:
            for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    assert h.hexdigest()==digest(full)
    manifest=OUT/'phase09-sha256.txt'; manifest.write_text(''.join(f'{digest(f)}  {f.name}\n' for f in [full,*parts,preview]))
    for f in [full,*parts,preview]:print(f.name,f.stat().st_size,digest(f))

if __name__=='__main__':main()
