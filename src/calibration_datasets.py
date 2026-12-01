"""Build independent synthetic contracts and labeled performance perturbations."""
from datetime import date,timedelta
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from generate_data import KEYS, generate, save
from kpi_engine import build_scenario, hash_file, ROOT


def construct(project,settings,split):
    exp=settings['splits'][split]
    path=project/'config/data_generation_config.json'
    model=json.loads(path.read_text()); model.update(exp)
    for key in ('days','countries','devices','campaigns_per_channel'):
        model[key]=settings[key]
    path.write_text(json.dumps(model,indent=2)+'\n')
    generate(project,model)
    folder=project/'data/clean'
    D={n:pd.read_csv(folder/f'{n}.csv') for n in KEYS}
    dim=pd.read_csv(project/'data/reference/dim_campaign.csv')
    # Separate stream prevents event plan randomness from altering normal generation.
    rng=np.random.default_rng(np.random.SeedSequence([exp['seed'],505]))
    combinations=[(k,level,amp) for k in settings['kpis'] for level,amp in settings['intensities'].items()]
    rng.shuffle(combinations)
    slots=np.arange(settings['first_event_offset'],settings['last_event_offset']+1,settings['event_spacing'])
    offsets=sorted(rng.choice(slots,len(combinations),replace=False))
    labels=[]
    for seq,((kpi,level,amp),offset) in enumerate(zip(combinations,offsets),1):
        start=date.fromisoformat(exp['start_date'])+timedelta(days=int(offset))
        duration=2 if level=='HIGH' else 1
        end=start+timedelta(days=duration-1)
        days=pd.date_range(start,end).strftime('%Y-%m-%d')
        country=str(rng.choice(model['countries']))
        source='crm_subscriptions' if kpi=='revenue' else str(rng.choice(['google_ads_daily','meta_ads_daily']))
        frame=D[source]
        if source=='crm_subscriptions':
            segment={'country':country}
            match=frame.transaction_date.isin(days)&frame.country.eq(country)
            n,d='revenue',None
            frame['revenue']=frame.revenue.astype(float)
            old=float(frame.loc[match,'revenue'].sum())
            frame.loc[match,'revenue']=(frame.loc[match,'revenue']*(1-amp)).round(2)
        else:
            own=['Paid Search','Display'] if source=='google_ads_daily' else ['Paid Social']
            campaign=str(rng.choice(dim.loc[dim.channel.isin(own),'campaign_id']))
            device=str(rng.choice(list(model['devices'])))
            segment={'campaign':campaign,'country':country,'device':device}
            match=frame.date.isin(days)&frame.country.eq(country)&frame.device.eq(device)&frame.campaign_id.eq(campaign)
            n,d={'spend':('spend',None),'conversions':('conversions',None),'cpa':('spend','conversions'),
                  'cpc':('spend','clicks'),'ctr':('clicks','impressions'),'platform_roas':('conversion_value','spend')}[kpi]
            old=float(frame.loc[match,n].sum()/(frame.loc[match,d].sum() or 1)) if d else float(frame.loc[match,n].sum())
            if kpi in ('spend','cpc'):
                frame.loc[match,'spend']=(frame.loc[match,'spend']*(1+2*amp)).round(2)
                if kpi=='spend':
                    # Increase traffic and conversions in parallel: spend is still unusual, ratios mostly preserved.
                    for field in ('impressions','clicks','conversions','conversion_value'):
                        frame.loc[match,field]=(frame.loc[match,field]*(1+2*amp)).round().astype(int)
            elif kpi in ('conversions','cpa'):
                frame.loc[match,'conversions']=(frame.loc[match,'conversions']*(1-amp)).round().astype(int)
                frame.loc[match,'conversion_value']=frame.loc[match,'conversions']*model['plan_prices']['plus']
                if kpi=='cpa':
                    frame.loc[match,'spend']=(frame.loc[match,'spend']*(1+amp)).round(2)
                # Preserve a defined ratio for cost experiments if the original slice had too few conversions.
                if kpi=='cpa' and not frame.loc[match,'conversions'].sum():
                    first=frame.index[match & frame.clicks.gt(0)][0]
                    frame.loc[first,['conversions','conversion_value']]=[1,model['plan_prices']['plus']]
            elif kpi=='ctr':
                frame.loc[match,'impressions']=(frame.loc[match,'impressions']/(1-amp)).round().astype(int)
            else:
                frame['conversion_value']=frame.conversion_value.astype(float)
                frame.loc[match,'conversion_value']=(frame.loc[match,'conversion_value']*(1-amp)).round(2)
        new=float(frame.loc[match,n].sum()/(frame.loc[match,d].sum() or 1)) if d else float(frame.loc[match,n].sum())
        direction='up' if kpi in ('spend','cpa','cpc') else 'down'
        changed=(new>old if direction=='up' else new<old)
        labels.append(dict(event_id=f'{split}-{seq:02}',date=start.isoformat(),end_date=end.isoformat(),source=source,
            kpi_id=kpi,segment=json.dumps(segment,sort_keys=True),direction=direction,intensity=level,
            scheduled_magnitude=amp,observed_effect=changed,original_value=old,modified_value=new))
    for name,frame in D.items():save(frame,folder/f'{name}.csv')
    return pd.DataFrame(labels)


def prepare(root,dest,split):
    settings=json.loads((root/'config/detector_experiment.json').read_text())
    destination=dest/'data/processed/calibration'/split
    kpi_dir=destination/'inputs/kpis'
    with TemporaryDirectory() as work:
        root2=Path(work)
        shutil.copytree(root/'config',root2/'config')
        shutil.copytree(root/'src',root2/'src',ignore=shutil.ignore_patterns('__pycache__'))
        labels=construct(root2,settings,split)
        meta,*_=build_scenario(root2,'baseline',kpi_dir)
        if any(s['gate']!='PASSED' for s in meta['quality_sources']):
            raise ValueError(f'Experiment split did not pass the unchanged quality gate: {split}')
        for folder in ('clean','reference'):
            shutil.copytree(root2/'data'/folder,destination/'inputs'/folder,dirs_exist_ok=True)
        shutil.copyfile(root2/'config/data_generation_config.json',destination/'inputs/data_generation_config.json')
    label_dir=dest/'tests/fixtures/calibration_labels'; label_dir.mkdir(parents=True,exist_ok=True)
    label=label_dir/f'{split}_labels.csv'; labels.to_csv(label,index=False,lineterminator='\n')
    meta['split']=split; meta['synthetic_seed']=settings['splits'][split]['seed']
    meta['source_hashes']={n:hash_file(destination/'inputs/clean'/f'{n}.csv') for n in KEYS}
    (destination/'inputs/kpi_quality_manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
    return destination,meta,label
