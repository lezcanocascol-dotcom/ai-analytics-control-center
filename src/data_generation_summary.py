"""Render the verified Phase 02 report and three clean-baseline charts."""
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

from generate_data import ROOT
from validate_synthetic_data import digest, read


def main(root=ROOT):
    report = json.loads((root/'logs/data_generation_log.json').read_text())
    if report['status'] != 'passed' or any(digest(root/p) != h for p,h in report['sha256'].items()):
        raise ValueError('Run validation on the current exports before generating the report.')
    out = root/'reports/figures'
    out.mkdir(parents=True,exist_ok=True)
    bg, mint, white = '#061719','#50FBB7','#FFFFFF'
    plt.rcParams.update({'figure.facecolor':bg,'axes.facecolor':bg,'text.color':white,
                         'axes.labelcolor':white,'xtick.color':white,'ytick.color':white,'axes.edgecolor':'#426063'})

    def finish(fig,filename):
        fig.tight_layout(pad=2)
        fig.savefig(out/f'{filename}.png',dpi=180)
        plt.close(fig)

    ga = read(root,'clean','ga4_daily').groupby('date').sessions.sum()
    fig,ax = plt.subplots(figsize=(10,4))
    ax.plot(pd.to_datetime(ga.index),ga,color=mint,lw=2)
    ax.set(title='Daily sessions | clean GA4 baseline',ylabel='Sessions')
    ax.grid(axis='y',alpha=.15)
    finish(fig,'daily_sessions')

    ads = pd.concat([read(root,'clean',n) for n in ('google_ads_daily','meta_ads_daily')])
    ads = ads.groupby('date')[['spend','conversions']].sum()
    fig,axes = plt.subplots(2,1,sharex=True,figsize=(10,6))
    for ax,col,unit,color in zip(axes,('spend','conversions'),('Spend (EUR)','Ad conversions'),(mint,white)):
        ax.plot(pd.to_datetime(ads.index),ads[col],color=color,lw=1.8)
        ax.set_ylabel(unit)
        ax.grid(axis='y',alpha=.15)
    axes[0].set_title('Daily spend and conversions | clean paid-media baseline')
    finish(fig,'daily_spend_and_conversions')

    fig,ax = plt.subplots(figsize=(10,4))
    bars = ax.barh(list(report['counts']),[x['raw'] for x in report['counts'].values()],color=mint)
    ax.bar_label(bars,fmt=lambda n:f'{int(n):,}',padding=6,color=white)
    ax.margins(x=.18)
    ax.set(title='Records by source | raw exports',xlabel='Rows')
    finish(fig,'record_counts')

    rows = '\n'.join(f"| `{name}.csv` | {v['clean']:,} | {v['raw']:,} |" for name,v in report['counts'].items())
    checks = '\n'.join(f'- {check}' for check in report['checks'])
    (root/'reports/data_generation_summary.md').write_text(f'''# Synthetic Data Generation Summary

The Phase 02 validation passed for {report['days']} consecutive days ({report['start_date']} to {report['end_date']}, inclusive), using seed {report['seed']}.

| Source | Clean rows | Raw rows |
| --- | ---: | ---: |
{rows}
| **Total** | **{report['total_clean']:,}** | **{report['total_raw']:,}** |

Totals count source rows, not customers or distinct events. Reference and evaluation files are excluded. The raw series has {report['anomalies']} controlled scenarios: {report['severity_counts']['low']} low, {report['severity_counts']['medium']} medium, and {report['severity_counts']['high']} high.

## Passed checks

{checks}

See `logs/data_generation_log.json` for counts and hashes and `logs/pytest_phase02.txt` for the test run. Clean snapshots are in `data/clean/`; altered inputs are in `data/raw/`. The synthetic fixture does not establish real-world detection accuracy.

## Figures

- [Daily sessions](figures/daily_sessions.png)
- [Daily spend and conversions](figures/daily_spend_and_conversions.png)
- [Rows by source](figures/record_counts.png)
''',encoding='utf-8')


if __name__ == '__main__':
    main()
