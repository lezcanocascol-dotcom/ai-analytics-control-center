"""Validate Phase 02 exports; this is not a production anomaly detector."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from generate_data import KEYS, METRICS, ROOT, generate, load_config
from inject_anomalies import inject, mask, score


def require(condition, label):
    if not condition:
        raise ValueError(label)


def read(root, folder, name):
    return pd.read_csv(root / 'data' / folder / f'{name}.csv')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(root, cfg, replay=True):
    dates = pd.date_range(cfg['start_date'],periods=cfg['days']).strftime('%Y-%m-%d').tolist()
    clean = {n:read(root,'clean',n) for n in KEYS}
    raw = {n:read(root,'raw',n) for n in KEYS}
    dim = read(root,'reference','dim_campaign')
    mapping = read(root,'reference','channel_mapping')
    dictionary = read(root,'reference','data_dictionary')
    calendar = read(root,'reference','dim_date')
    require(calendar.date.tolist() == dates,'calendar coverage')
    for frame, fields in [(dim,['campaign_id']),(dim,['campaign_name']),
                          (mapping,['source','medium']),(dictionary,['table','field'])]:
        require(not frame.duplicated(fields).any(),f'reference duplicate: {fields}')
    for name, keys in KEYS.items():
        frame = clean[name]
        dirty = raw[name]
        spec = dictionary[dictionary.table.eq(name)]
        require(list(frame.columns) == list(dirty.columns) == spec.field.tolist(),f'{name}: schema')
        require(set(keys)==set(spec.loc[spec.key_role.eq('PK part'),'field']),f'{name}: documented grain')
        require(not frame.isna().any().any() and not frame.duplicated(keys).any(),f'{name}: null or duplicate')
        date_key = 'transaction_date' if name == 'crm_subscriptions' else 'date'
        require(sorted(frame[date_key].unique()) == dates,f'{name}: clean coverage')
        require(sorted(dirty[date_key].unique()) == dates,f'{name}: raw coverage')
        numeric = frame[list(METRICS.intersection(frame.columns))].to_numpy()
        require((np.isfinite(numeric) & (numeric>=0)).all(),f'{name}: invalid metric')
        require(frame.country.isin(cfg['countries']).all(),f'{name}: country')
        if 'currency' in frame:
            require(frame.currency.eq(cfg['currency']).all(),f'{name}: currency')
        if 'device' in frame:
            require(frame.device.isin(cfg['devices']).all(),f'{name}: device')
        if 'campaign_id' in frame:
            require(frame.campaign_id.isin(dim.campaign_id).all(),f'{name}: campaign FK')
        if name == 'ga4_daily':
            require(frame.merge(mapping,on=['source','medium','channel']).shape[0] == len(frame),'GA4 UTM FK')
            require(frame.merge(dim,left_on=['campaign','channel','source','medium'],right_on=['campaign_name','channel','source','medium']).shape[0] == len(frame),'GA4 campaign FK')
            require(frame.landing_page.isin(cfg['landing_pages']).all(),'GA4 landing page')
            require(frame[['users','engaged_sessions','key_events']].le(frame.sessions,axis=0).all().all(),'GA4 metrics')
            campaigns = len(dim) * len(cfg['landing_pages'])
        elif name != 'crm_subscriptions':
            require(frame.merge(dim,on=['campaign_id','campaign_name']).shape[0] == len(frame),f'{name}: campaign naming')
            channels = ['Paid Search','Display'] if name == 'google_ads_daily' else ['Paid Social']
            require(frame.campaign_id.isin(dim.loc[dim.channel.isin(channels),'campaign_id']).all(),f'{name}: ad platform')
            campaigns = int(dim.channel.isin(channels).sum())
            if 'adset_id' in frame:
                require((frame.adset_id.eq(frame.campaign_id+'-A1') | frame.adset_id.eq(frame.campaign_id+'-A2')).all(),'Meta ad set FK')
                campaigns *= 2
            require(((frame.conversions <= frame.clicks) & (frame.clicks <= frame.impressions)).all(),f'{name}: funnel metrics')
            require(frame.conversion_value.eq(frame.conversions*cfg['plan_prices']['plus']).all(),f'{name}: conversion value')
        else:
            require(frame.merge(dim,left_on=['campaign_id','acquisition_source'],right_on=['campaign_id','channel']).shape[0]==len(frame),'CRM acquisition channel')
            require(frame.acquisition_date.isin(dates).all() and frame.acquisition_date.le(frame.transaction_date).all(),'CRM acquisition dates')
            ordered = frame.sort_values(['customer_id','transaction_date'])
            signup = ordered.transaction_type.eq('signup')
            cancel = ordered.transaction_type.eq('cancellation')
            require(ordered.transaction_type.isin(['signup','renewal','cancellation']).all(),'CRM transaction types')
            require(signup.equals(~ordered.customer_id.duplicated()) and ordered.loc[signup,'acquisition_date'].eq(ordered.loc[signup,'transaction_date']).all(),'CRM first transaction')
            require(ordered.loc[cancel,'customer_id'].isin(ordered.drop_duplicates('customer_id',keep='last').loc[lambda f:f.transaction_type.eq('cancellation'),'customer_id']).all() and not ordered.loc[cancel,'customer_id'].duplicated().any(),'CRM cancellation last')
            require(ordered.subscription_status.eq(np.where(cancel,'cancelled','active')).all(),'CRM status')
            require(ordered.revenue.eq(ordered.subscription_plan.map(cfg['plan_prices']).mask(cancel,0)).all(),'CRM revenue')
            intervals = pd.to_datetime(ordered.transaction_date).groupby(ordered.customer_id).diff().dt.days
            require(intervals[~signup].eq(cfg['billing_days']).all(),'CRM renewal cadence')
            continue
        expected = campaigns * len(cfg['countries']) * len(cfg['devices'])
        require(frame.groupby('date').size().eq(expected).all(),f'{name}: complete daily grain')
    fixture = root/'tests/fixtures/anomaly_ground_truth.csv'
    truth = pd.read_csv(fixture)
    require(truth.anomaly_id.tolist()==[f'AN{i:02}' for i in range(1,13)] and truth.affected_date.is_unique,'fixture IDs and no date overlap')
    require(set(truth.severity)=={'low','medium','high'},'fixture severity coverage')
    require(not truth.isna().any().any(),'fixture completeness')
    for row in truth.itertuples():
        selector = json.loads(row.affected_segment)
        date_key = 'transaction_date' if row.source=='crm_subscriptions' else 'date'
        selector[date_key] = row.affected_date
        a,b = clean[row.source],raw[row.source]
        ma,mb = mask(a,selector),mask(b,selector)
        denom = None
        if row.anomaly_id=='AN09':
            cid = dim.loc[dim.campaign_name.eq(selector['campaign']),'campaign_id'].iloc[0]
            denom = int(mask(clean['crm_subscriptions'],{'transaction_date':row.affected_date,
                        'transaction_type':'signup','country':selector['country'],'campaign_id':cid}).sum())
        old = score(a.loc[ma], row.affected_metric,denom)
        new = score(b.loc[mb], row.affected_metric,denom)
        require(np.isclose(old,row.original_value) and np.isclose(new,row.modified_value),row.anomaly_id+' metric evidence')
        down = row.anomaly_id in {'AN03','AN05','AN08','AN11','AN12'}
        require(new < old if down else new > old,row.anomaly_id+' direction')
        if row.anomaly_id=='AN01':
            require(b.loc[mb].duplicated(KEYS[row.source]).sum()==1,'AN01 duplicate key')
    for name in KEYS:
        a,b = clean[name],raw[name]
        for row in truth.loc[truth.source.eq(name)].itertuples():
            segment = json.loads(row.affected_segment)
            segment['transaction_date' if name=='crm_subscriptions' else 'date'] = row.affected_date
            a,b = a.loc[~mask(a,segment)],b.loc[~mask(b,segment)]
        pd.testing.assert_frame_equal(a.reset_index(drop=True),b.reset_index(drop=True),check_dtype=False)
    paths = sorted([*root.glob('data/clean/*.csv'),*root.glob('data/raw/*.csv'),*root.glob('data/reference/*.csv'),fixture])
    hashes = {p.relative_to(root).as_posix():digest(p) for p in paths}
    if replay:
        with TemporaryDirectory() as directory:
            target = Path(directory)
            generate(target,cfg)
            before = {name:digest(target/name) for name in hashes if name.startswith('data/clean/')}
            inject(target,cfg)
            require(all(digest(target/n)==h for n,h in before.items()),'injection modified clean data')
            require(all(digest(target/n)==h for n,h in hashes.items()),'replay SHA-256 mismatch')
    counts = {n:{'clean':len(clean[n]),'raw':len(raw[n])} for n in KEYS}
    require(sum(v['raw'] for v in counts.values())>50000,'volume target')
    return {'status':'passed','seed':cfg['seed'],'start_date':dates[0],'end_date':dates[-1],
            'days':len(dates),'counts':counts,'total_clean':sum(v['clean'] for v in counts.values()),
            'total_raw':sum(v['raw'] for v in counts.values()),'anomalies':len(truth),
            'severity_counts':truth.severity.value_counts().to_dict(),
            'checks':['schema and grain','unique clean keys','reference integrity','date coverage',
                      'clean metric and subscription consistency','fixture evidence and directions',
                      'no changes outside intended slices'] + (['clean preservation','byte-identical replay'] if replay else []),
            'sha256':hashes}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    root = parser.parse_args().root
    report = validate(root,load_config())
    text = json.dumps(report,indent=2)+'\n'
    (root/'logs').mkdir(exist_ok=True)
    (root/'logs/data_generation_log.json').write_text(text)
    print(text,end='')
