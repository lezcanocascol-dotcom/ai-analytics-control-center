"""Generate deterministic synthetic subscriptions and acquisition exports."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'config/data_generation_config.json'
KEYS = {
    'ga4_daily': ['date', 'landing_page', 'source', 'medium', 'campaign', 'device', 'country'],
    'google_ads_daily': ['date', 'campaign_id', 'country', 'device'],
    'meta_ads_daily': ['date', 'campaign_id', 'adset_id', 'country', 'device'],
    'crm_subscriptions': ['transaction_id'],
}
METRICS = {'users', 'sessions', 'engaged_sessions', 'key_events', 'impressions', 'clicks',
           'spend', 'conversions', 'conversion_value', 'revenue'}


def save(frame, path, precision="%.2f"):
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, lineterminator='\n', float_format=precision)


def load_config():
    return json.loads(CONFIG.read_text())


def generate(root, cfg):
    rng = np.random.default_rng(cfg['seed'])
    dates = pd.date_range(cfg['start_date'], periods=cfg['days'])
    calendar = dates.strftime('%Y-%m-%d').tolist()
    plans = cfg['plan_prices']
    campaigns = []
    for i, (channel, (source, medium)) in enumerate(cfg['channels'].items()):
        for j in range(cfg['campaigns_per_channel']):
            campaigns.append((f'C{i:02}{j:02}', f'{channel.lower().replace(" ", "_")}_{j+1}',
                              channel, source, medium, rng.uniform(.72, 1.28)))
    rows = {name: [] for name in KEYS}
    due = {}
    count = 0
    for day, date in enumerate(calendar):
        weekday = dates[day].weekday()
        demand = (1 + cfg['daily_growth'] * day) * (cfg['weekend_multiplier'] if weekday >= 5 else 1)
        demand *= [1, 1.03, 1.08, 1.06, .95, .92, .87][weekday]
        for cid, name, channel, source, medium, lift in campaigns:
            for k, country in enumerate(cfg['countries']):
                for device, weight in cfg['devices'].items():
                    for page in cfg['landing_pages']:
                        sessions = 10 + rng.poisson(34 * demand * lift * weight / (1 + .21 * k))
                        events = rng.binomial(sessions, (.075 if device == 'desktop' else .05) * lift * (1 + .11*np.sin(day/6)))
                        rows['ga4_daily'].append((date, page, source, medium, name, channel, device, country,
                                                  sessions-rng.binomial(sessions,.10), sessions,
                                                  rng.binomial(sessions,.61), events))
                        for _ in range(rng.binomial(events, .23)):
                            count += 1
                            plan = str(rng.choice(list(plans), p=[.58,.30,.12]))
                            customer = (f'SYN-{count:07}', date, channel, cid, plan, country)
                            rows['crm_subscriptions'].append((*customer, date, 'signup', 'active', plans[plan]))
                            due.setdefault(day + cfg['billing_days'], []).append(customer)
                    if channel not in {'Paid Search', 'Display', 'Paid Social'}:
                        continue
                    meta = channel == 'Paid Social'
                    for adset in (('A1', 'A2') if meta else (None,)):
                        imp = 120 + rng.poisson(680 * demand * lift * weight * (1+.17*np.sin(day/8+k)))
                        clicks = rng.binomial(imp, .050 if device == 'desktop' else .037)
                        conv = rng.binomial(clicks, .12 * lift)
                        spend = round(clicks * rng.uniform(.55, 1.35) * (1+.12*np.sin(day/6)), 2)
                        key = (date, cid, name) + ((f'{cid}-{adset}',) if meta else ()) + (country,device)
                        rows['meta_ads_daily' if meta else 'google_ads_daily'].append(
                            (*key, imp, clicks, spend, conv, round(conv * plans['plus'],2), cfg['currency']))
        for customer in due.pop(day, []):
            cancel = rng.random() < cfg['churn_probability']
            rows['crm_subscriptions'].append((*customer, date, 'cancellation' if cancel else 'renewal',
                                              'cancelled' if cancel else 'active', 0 if cancel else plans[customer[4]]))
            if not cancel:
                due.setdefault(day + cfg['billing_days'], []).append(customer)
    ad_fields = 'country device impressions clicks spend conversions conversion_value currency'
    fields = {
        'ga4_daily': 'date landing_page source medium campaign channel device country users sessions engaged_sessions key_events',
        'google_ads_daily': 'date campaign_id campaign_name '+ad_fields,
        'meta_ads_daily': 'date campaign_id campaign_name adset_id '+ad_fields,
        'crm_subscriptions': 'customer_id acquisition_date acquisition_source campaign_id subscription_plan country transaction_date transaction_type subscription_status revenue',
    }
    tables = {n: pd.DataFrame(r, columns=fields[n].split()) for n,r in rows.items()}
    crm = tables['crm_subscriptions']
    crm.insert(0, 'transaction_id', [f'TXN-{n:07}' for n in range(1,len(crm)+1)])
    crm['currency'] = cfg['currency']
    crm['customer_segment'] = crm['subscription_plan'].map(dict(zip(plans, ['entry','growth','premium'])))
    ref = {
        'dim_campaign': pd.DataFrame([x[:5] for x in campaigns], columns='campaign_id campaign_name channel source medium'.split()),
        'dim_date': pd.DataFrame({'date':calendar,'weekday':dates.day_name(),'is_weekend':dates.day_of_week>=5}),
        'channel_mapping': pd.DataFrame([(s,m,c) for c,(s,m) in cfg['channels'].items()],columns=['source','medium','channel']),
    }
    ref_keys = {'dim_campaign':['campaign_id'], 'dim_date':['date'], 'channel_mapping':['source','medium'], 'data_dictionary':['table','field']}
    relations = {'date':'dim_date.date','transaction_date':'dim_date.date','acquisition_date':'dim_date.date',
                 'campaign_id':'dim_campaign.campaign_id','campaign':'dim_campaign.campaign_name',
                 'campaign_name':'dim_campaign.campaign_name'}
    dictionary = []
    for name, cols in {**{n:f.columns for n,f in tables.items()}, **{n:f.columns for n,f in ref.items()},
                       'data_dictionary': 'table field type key_role reference grain_or_rule'.split()}.items():
        keys = (KEYS | ref_keys)[name]
        for field in cols:
            typ = ('date' if field.endswith('date') else 'decimal' if field in {'spend','conversion_value','revenue'} else
                   'integer' if field in METRICS else 'boolean' if field=='is_weekend' else 'string')
            fk = relations.get(field,'') if name in KEYS else ''
            rule = ('Nonnegative; EUR for monetary amounts' if field in METRICS else
                    'EUR' if field == 'currency' else 'Required in clean data')
            if name == 'data_dictionary' and field == 'reference':
                rule = 'Empty when not a foreign key'
            dictionary.append((name,field,typ,'PK part' if field in keys else 'attribute',fk,
                               f"One row per {' + '.join(keys)}. {rule}."))
    ref['data_dictionary'] = pd.DataFrame(dictionary, columns='table field type key_role reference grain_or_rule'.split())
    for folder, frames in [('clean',tables), ('reference',ref)]:
        for name, frame in frames.items():
            save(frame, root/'data'/folder/f'{name}.csv')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT)
    generate(p.parse_args().root, load_config())
