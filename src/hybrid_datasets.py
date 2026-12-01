"""Independent split generation plus predeclared hierarchical and persistent cases."""
from datetime import date,timedelta
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from calibration_datasets import construct
from generate_data import KEYS, save
from hierarchical_monitoring import GA,CRM,BOTH,ADS
from kpi_engine import build_scenario, hash_file


def extend(project,config,split,labels):
    exp=config['splits'][split]; rng=np.random.default_rng(exp['seed']+41)
    folder=project/'data/clean'
    data={n:pd.read_csv(folder/f'{n}.csv') for n in KEYS}
    dim=pd.read_csv(project/'data/reference/dim_campaign.csv')
    outcomes=[]
    for i,plan in enumerate(config['additional_events'],1):
        start=date.fromisoformat(exp['start_date'])+timedelta(days=plan['offset'])
        end=start+timedelta(days=plan['duration']-1); days=pd.date_range(start,end).strftime('%Y-%m-%d')
        k=plan['kpi']; level=plan['level']; factor=plan['factor']; country=str(rng.choice(config['countries'])); labelseg={}
        if k=='revenue':
            source=CRM; f=data[source]; mask=f.transaction_date.isin(days)
            if level=='segment':mask &= f.country.eq(country); labelseg={'country':country}
            field='revenue'; change=lambda a:(a*factor).round(2)
        elif k in ('conversions','ctr'):
            source=str(rng.choice(ADS)); f=data[source]; mask=f.date.isin(days)
            options=['Paid Search','Display'] if source==ADS[0] else ['Paid Social']
            campaigns=dim.loc[dim.channel.isin(options)]
            if level=='campaign':
                cid=str(rng.choice(campaigns.campaign_id)); mask &= f.campaign_id.eq(cid); labelseg={'campaign':cid}
            else:
                channel=str(rng.choice(options)); mask &= f.campaign_id.isin(campaigns.loc[campaigns.channel.eq(channel),'campaign_id']); labelseg={'channel':channel}
            field='impressions' if k=='ctr' else 'conversions'; change=lambda a:(a*factor).round().astype(int)
        else:
            source=GA if k=='sessions' else BOTH; f=data[GA]
            c=dim.loc[dim.channel.eq('Organic Search')].sample(1,random_state=exp['seed']).iloc[0]
            labelseg={'campaign':c.campaign_id,'country':country}; mask=f.date.isin(days)&f.campaign.eq(c.campaign_name)&f.country.eq(country)
            if k=='sessions':
                device=str(rng.choice(list(config['devices']))); labelseg['device']=device; mask &= f.device.eq(device)
            field='sessions' if k=='sessions' else 'key_events'; change=lambda a:(a*factor).round().astype(int)
        old=float(f.loc[mask,field].sum()); f.loc[mask,field]=change(f.loc[mask,field]); new=float(f.loc[mask,field].sum())
        if k=='conversions':f.loc[mask,'conversion_value']=f.loc[mask,'conversions']*24
        direction='up' if k in ('sessions','ga4_events_per_signup') else 'down'
        outcomes.append(dict(event_id=f'{split}-H{i:02}',date=start.isoformat(),end_date=end.isoformat(),source=source,kpi_id=k,
          segment=json.dumps(labelseg,sort_keys=True),direction=direction,intensity='LOW' if i==6 else 'CRITICAL' if i==1 else 'HIGH',
          scheduled_magnitude=abs(factor-1),observed_effect=new!=old,original_value=old,modified_value=new,level=level))
    for n,f in data.items():save(f,folder/f'{n}.csv')
    return pd.concat([labels.assign(level='segment'),pd.DataFrame(outcomes)],ignore_index=True)


def prepare(root,split,config):
    dest=root/'data/processed/hybrid'/split
    with TemporaryDirectory() as work:
        project=Path(work)
        shutil.copytree(root/'config',project/'config'); shutil.copytree(root/'src',project/'src',ignore=shutil.ignore_patterns('__pycache__'))
        labels=extend(project,config,split,construct(project,config,split))
        meta,*_=build_scenario(project,'baseline',dest/'inputs/kpis')
        if any(s['gate']!='PASSED' for s in meta['quality_sources']):raise ValueError(f'Failed experiment quality gate: {split}')
        for folder in ('clean','reference'):
            shutil.copytree(project/'data'/folder,dest/'inputs'/folder,dirs_exist_ok=True)
        shutil.copyfile(project/'config/data_generation_config.json',dest/'inputs/data_generation_config.json')
    meta['seed']=config['splits'][split]['seed']
    meta['source_hashes']={n:hash_file(dest/'inputs/clean'/f'{n}.csv') for n in KEYS}
    (dest/'inputs/manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
    target=root/'tests/fixtures/hybrid_labels'/f'{split}.csv';target.parent.mkdir(parents=True,exist_ok=True)
    labels.to_csv(target,index=False,lineterminator='\n')
    return dest,meta,target
