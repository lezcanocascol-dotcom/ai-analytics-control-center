"""Copy clean exports and apply twelve date-isolated evaluation scenarios."""
import argparse
import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from generate_data import KEYS, ROOT, load_config, save

CASES = [
    ('duplicate_records','ga4_daily','row_count','low','Detect repeated grain keys within the slice.'),
    ('required_null','google_ads_daily','null_count','low','Detect absent spend on one record.'),
    ('missing_combination','meta_ads_daily','row_count','low','Detect the missing expected ad set combination.'),
    ('inconsistent_utm','ga4_daily','utm_mismatches','medium','Detect an unmapped medium on a campaign slice.'),
    ('conversion_drop','google_ads_daily','conversions','high','Detect a drop in conversions relative to baseline.'),
    ('cpa_increase','meta_ads_daily','cpa','medium','Detect increased cost per conversion.'),
    ('session_spike','ga4_daily','sessions_per_event','high','Detect growth in sessions with unchanged key events.'),
    ('revenue_drop','crm_subscriptions','revenue','high','Detect a drop in recognized revenue.'),
    ('ga4_crm_divergence','ga4_daily','events_per_crm_signup','high','Detect an abnormally high GA4 events to CRM signups ratio.'),
    ('spend_spike','google_ads_daily','spend','high','Detect a spend spike with unchanged conversions.'),
    ('ctr_drop','meta_ads_daily','ctr','medium','Detect lower click-through rate.'),
    ('partial_load','google_ads_daily','row_count','high','Detect missing country slices across half the daily load.'),
]


def mask(frame, segment):
    match = pd.Series(True, index=frame.index)
    for key, value in segment.items():
        match &= frame[key].isin(value if isinstance(value,list) else [value])
    return match


def score(rows, metric, denominator=None):
    if metric == 'row_count':
        return len(rows)
    if metric == 'null_count':
        return int(rows.spend.isna().sum())
    if metric == 'utm_mismatches':
        return int(rows.medium.eq('UTM_unmapped').sum())
    ratios = {'cpa': ('spend','conversions'), 'ctr': ('clicks','impressions'),
              'sessions_per_event': ('sessions','key_events')}
    if metric in ratios:
        a,b = ratios[metric]
        return round(float(rows[a].sum() / rows[b].sum()),6)
    if metric == 'events_per_crm_signup':
        return round(float(rows.key_events.sum()/denominator),6)
    return round(float(rows[metric].sum()),2)


def inject(root, cfg):
    tables = {n:pd.read_csv(root/'data/clean'/f'{n}.csv') for n in KEYS}
    dim = pd.read_csv(root/'data/reference/dim_campaign.csv')
    first = lambda channel: dim.loc[dim.channel.eq(channel)].iloc[0]
    country = cfg['countries'][0]
    device = next(iter(cfg['devices']))
    search, social, organic = map(first, ['Paid Search','Paid Social','Organic Search'])
    offsets = cfg['anomaly_offsets']
    if len(offsets) != 12 or len(set(offsets)) != 12 or not all(0 <= i < cfg['days'] for i in offsets):
        raise ValueError('Provide twelve distinct in-range anomaly offsets.')
    evidence = []
    for i, (kind, source, metric, severity, expected) in enumerate(CASES, 1):
        day = (date.fromisoformat(cfg['start_date']) + timedelta(days=offsets[i-1])).isoformat()
        frame = tables[source]
        segment = {'country':country,'device':device}
        if source == 'ga4_daily':
            segment['campaign'] = organic.campaign_name
        elif source == 'meta_ads_daily':
            segment['campaign_id'] = social.campaign_id
        elif source == 'google_ads_daily':
            segment['campaign_id'] = search.campaign_id
        else:
            segment = {'country':country}
        if i in (1, 4):
            segment['landing_page'] = cfg['landing_pages'][0]
        if i == 3:
            segment['adset_id'] = f'{social.campaign_id}-A1'
        if i == 9:
            del segment['device']
        if i == 12:
            segment = {'country':cfg['countries'][len(cfg['countries'])//2:]}
        key = 'transaction_date' if i == 8 else 'date'
        selector = {key:day, **segment}
        idx = frame.index[mask(frame,selector)]
        if len(idx) == 0:
            raise ValueError(f'Empty target for AN{i:02}')
        denom = None
        if i == 9:
            crm = tables['crm_subscriptions']
            denom = int(mask(crm,{'transaction_date':day,'transaction_type':'signup',
                                  'campaign_id':organic.campaign_id,'country':country}).sum())
        original = score(frame.loc[idx],metric,denom)
        if i == 1:
            frame = pd.concat([frame,frame.loc[idx]],ignore_index=True)
        elif i == 2:
            frame.loc[idx,'spend'] = float('nan')
        elif i in (3,12):
            frame = frame.drop(idx)
        elif i == 4:
            frame.loc[idx,'medium'] = 'UTM_unmapped'
        elif i == 5:
            frame.loc[idx,'conversions'] //= 4
            frame.loc[idx,'conversion_value'] = frame.loc[idx,'conversions'] * cfg['plan_prices']['plus']
        elif i in (6,10):
            frame.loc[idx,'spend'] = (frame.loc[idx,'spend'] * (1.55 if i == 6 else 3)).round(2)
        elif i == 7:
            frame.loc[idx,'sessions'] *= 3
        elif i == 8:
            frame['revenue'] = frame.revenue.astype(float)
            frame.loc[idx,'revenue'] = (frame.loc[idx,'revenue'] * .25).round(2)
        elif i == 9:
            frame.loc[idx,'key_events'] *= 6
        elif i == 11:
            frame.loc[idx,'impressions'] = (frame.loc[idx,'impressions'] * 1.65).round().astype(int)
        tables[source] = frame
        modified = score(frame.loc[mask(frame,selector)],metric,denom)
        if original == modified:
            raise ValueError(f'No measurable change for AN{i:02}')
        evidence.append((f'AN{i:02}',kind,source,day,json.dumps(segment,sort_keys=True),metric,original,
                         modified,severity,expected,f'{kind.replace("_"," ").capitalize()} on controlled date and segment.'))
    for n,f in tables.items():
        save(f, root/'data/raw'/f'{n}.csv')
    save(pd.DataFrame(evidence,columns='anomaly_id anomaly_type source affected_date affected_segment affected_metric original_value modified_value severity expected_detection description'.split()),
         root/'tests/fixtures/anomaly_ground_truth.csv', precision='%.6f')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT)
    inject(p.parse_args().root,load_config())
