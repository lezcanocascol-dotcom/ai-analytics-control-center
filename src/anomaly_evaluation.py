"""Post-freeze controlled evaluation; isolated inputs are never used in production."""
from datetime import date
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from time import perf_counter

import pandas as pd

from generate_data import KEYS, generate, load_config, save as generator_save
from inject_anomalies import inject, mask
from kpi_engine import build_scenario, hash_file, save


def verify_freeze(root):
    freeze=root/'logs/anomaly_detector_frozen.sha256'
    for line in freeze.read_text().splitlines():
        expected,rel=line.split(maxsplit=1)
        if hash_file(root/rel)!=expected:
            raise ValueError(f'Frozen rule or implementation differs: {rel}')
    return hash_file(freeze)


def performance(tp,fp,fn):
    precision=tp/(tp+fp) if tp+fp else None
    recall=tp/(tp+fn) if tp+fn else None
    f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None
    return dict(true_positives=tp,false_positives=fp,false_negatives=fn,precision=precision,recall=recall,f1=f1)


def native_segment(segment,source,campaign_names):
    out=dict(segment)
    if 'campaign_id' in out:
        out['campaign']=out.pop('campaign_id')
    elif source=='ga4_daily' and 'campaign' in out:
        out['campaign']=campaign_names[out['campaign']]
    return out


def cases_score(truth,alerts,availability,criteria,campaign_names):
    mapped=criteria['cases']; delay=criteria['allowed_delay_days']
    results=[]; claimed=set(); duplicate_hits=set()
    for row in truth.loc[truth.anomaly_id.isin(mapped)].itertuples():
        kid,direction=mapped[row.anomaly_id]
        source=f'{row.source}+crm_subscriptions' if kid=='ga4_events_per_signup' else row.source
        segment=native_segment(json.loads(row.affected_segment),row.source,campaign_names)
        key=json.dumps(segment,sort_keys=True)
        anchor=date.fromisoformat(row.affected_date)
        def restrict(frame):
            same=frame.loc[frame.kpi_id.eq(kid)&frame.source.eq(source)&frame.segment.eq(key)]
            days=pd.to_datetime(same.date).dt.date
            return same.loc[days.map(lambda d:0<=(d-anchor).days<=delay).astype(bool)]
        assessed=restrict(availability)
        matches=restrict(alerts).loc[lambda f:f.anomaly_type.eq(direction)].sort_values(['date','alert_id'])
        evaluable=assessed.status.isin(['NORMAL','ANOMALY']).any()
        hit=bool(len(matches)) and evaluable
        first=matches.iloc[0] if hit else None
        if hit:
            claimed.add(first.alert_id)
            duplicate_hits.update(matches.alert_id.iloc[1:])
        results.append(dict(anomaly_id=row.anomaly_id,date=row.affected_date,source=source,kpi_id=kid,segment=key,direction=direction,
            evaluable=bool(evaluable),detected=hit,alert_id=first.alert_id if hit else None,
            detection_delay_days=(date.fromisoformat(first.date)-anchor).days if hit else None,
            evaluation_reason=('Detected' if hit else 'No matching alert' if evaluable else
                               '; '.join(sorted(set(assessed.status))) or 'No matching monitored series')))
    if {r['anomaly_id'] for r in results}!=set(mapped):
        raise ValueError('Ground truth is missing one or more configured evaluation cases')
    tp=sum(r['detected'] for r in results); evaluable=sum(r['evaluable'] for r in results)
    # Precision proxy: unmatched alerts on the controlled dataset are operational review candidates.
    unmatched=set(alerts.alert_id)-claimed-duplicate_hits
    stats=performance(tp,len(unmatched),evaluable-tp)
    stats.update(expected=len(results),evaluable=evaluable,not_evaluable=len(results)-evaluable,
                 detection_coverage=evaluable/len(results),
                 detection_delay_days=[r['detection_delay_days'] for r in results if r['detected']],
                 duplicate_same_case_alerts=len(duplicate_hits),cases=results,
                 false_positive_definition='Unmatched consolidated alerts on isolated fixtures; not proof of no real deviation.')
    return stats


def evaluate(root,dest):
    from anomaly_detection_engine import run_scenario
    begin=perf_counter(); fingerprint=verify_freeze(root)
    cfg=json.loads((root/'config/anomaly_detection_config.json').read_text())
    truth=pd.read_csv(root/'tests/fixtures/anomaly_ground_truth.csv')
    cases=truth.loc[truth.anomaly_id.isin(cfg['evaluation']['cases'])]
    with TemporaryDirectory() as work:
        project=Path(work)
        shutil.copytree(root/'config',project/'config')
        shutil.copytree(root/'src',project/'src',ignore=shutil.ignore_patterns('__pycache__'))
        # Reuse the Phase 02 generator and injector; select only the performance slices after freeze.
        model=load_config()
        generate(project,model)
        inject(project,model)
        preserved={}
        for name in KEYS:
            base=project/'data/clean'/f'{name}.csv'
            if hash_file(base)!=hash_file(root/'data/clean'/f'{name}.csv'):
                raise ValueError('Generated clean snapshot differs from Phase 02')
            clean=pd.read_csv(base); altered=pd.read_csv(project/'data/raw'/f'{name}.csv')
            for row in cases.loc[cases.source.eq(name)].itertuples():
                field='transaction_date' if name=='crm_subscriptions' else 'date'
                subset={field:row.affected_date,**json.loads(row.affected_segment)}
                a,b=mask(clean,subset),mask(altered,subset)
                if sum(a)!=sum(b) or not sum(a):
                    raise ValueError(f'Performance-only case does not preserve grain: {row.anomaly_id}')
                clean=pd.concat([clean.loc[~a],altered.loc[b]],ignore_index=True)
            generator_save(clean,base)
            preserved[name]=hash_file(base)
        stage=project/'evaluation_kpis'
        kpi,*_=build_scenario(project,'baseline',stage)
        gates={r['source']:r['gate'] for r in kpi['quality_sources']}
        if any(state!='PASSED' for state in gates.values()):
            raise ValueError('Performance-only evaluation fixtures failed quality: '+json.dumps(gates))
        result=run_scenario('evaluation',stage,kpi,root,dest)
        final=dest/'data/processed/anomalies/evaluation'
        for path in sorted((project/'data/clean').glob('*.csv')):
            target=final/'fixtures'/path.name; target.parent.mkdir(exist_ok=True)
            shutil.copyfile(path,target)
    alerts=pd.read_csv(final/'anomaly_alerts.csv'); availability=pd.read_csv(final/'detection_availability.csv')
    dim=pd.read_csv(root/'data/reference/dim_campaign.csv')
    stats=cases_score(truth,alerts,availability,cfg['evaluation'],dict(zip(dim.campaign_name,dim.campaign_id)))
    stats.update(freeze_sha256=fingerprint,fixture_sha256=preserved,fixture_gate=gates,
                 allowed_delay_days=cfg['evaluation']['allowed_delay_days'])
    (dest/'logs').mkdir(parents=True,exist_ok=True)
    stats=json.loads(json.dumps(stats,default=lambda value: value.item()))
    (dest/'logs/anomaly_evaluation_results.json').write_text(json.dumps(stats,indent=2)+'\n')
    save(pd.DataFrame(stats['cases']),final/'evaluation_matches.csv')
    result['seconds_including_fixture_build']=round(perf_counter()-begin,3)
    return result,stats
