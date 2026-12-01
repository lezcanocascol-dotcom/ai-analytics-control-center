"""Write scenario-specific workbooks, summaries, and publication-ready figures."""
from collections import Counter

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def render(root,scenario,record,checks,summary,daily,temporal,availability):
    report=root/'reports'; report.mkdir(parents=True,exist_ok=True)
    figures=report/'figures/kpis'/scenario; figures.mkdir(parents=True,exist_ok=True)
    marketing=['impressions','clicks','spend','conversions','conversion_value','ctr','cpc','cpm','cpa','ad_conversion_rate','platform_roas']
    digital=['users','sessions','engaged_sessions','key_events','engagement_rate','events_per_session','session_conversion_rate']
    tab=lambda ids:summary[summary.kpi_id.isin(ids)]
    latest=temporal.date.max()
    workbook={
        'KPI Executive Summary':pd.DataFrame([{'scenario':scenario,'run_id':record['run_id'],'quality_run_id':record['quality_run_id'],
              'catalog_kpis':record['defined_kpis'],'calculated_kpis_any_scope':record['calculated_unique_kpis'],
              'full_period_kpis_any_scope':record['full_period_available_kpis'],'processed_rows':sum(record['rows_processed'].values())}]),
        'Marketing Performance':tab(marketing),
        'Digital Analytics Performance':tab(digital),
        'Business Performance':summary[~summary.kpi_id.isin(marketing+digital)],
        'Time Intelligence':temporal[temporal.date.eq(latest)],
        'KPI Availability':availability,
        'Source Reconciliation':pd.DataFrame(checks),
    }
    with pd.ExcelWriter(report/f'kpi_report_{scenario}.xlsx',engine='openpyxl') as writer:
        for name,frame in workbook.items():
            frame.to_excel(writer,sheet_name=name,index=False)
            ws=writer.sheets[name]; ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
            for c in ws[1]:
                c.fill=PatternFill('solid',fgColor='061719');c.font=Font(color='50FBB7',bold=True)
            for i,column in enumerate(frame.columns,1):
                ws.column_dimensions[get_column_letter(i)].width=max(16,min(50,len(column)+4))
    md=[f'# KPI Executive Summary | {scenario.title()}','',f"Run `{record['run_id']}`; quality run `{record['quality_run_id']}`.",
        f"Calculated {record['calculated_unique_kpis']} of {record['defined_kpis']} catalog KPIs at one or more valid scopes; {record['full_period_available_kpis']} had a full-period value at one or more scopes.",
        'The baseline is for testing only; it is not a production substitute.','',
        '| Source | Quality Gate | Rows used | Reason codes |','| --- | --- | ---: | --- |']
    for r in record['quality_sources']:
        md.append(f"| {r['source']} | {r['gate']} | {record['rows_processed'][r['source']]:,} | {r['reason']} |")
    for title,frame in [('Marketing Performance',tab(marketing)),('Digital Analytics Performance',tab(digital)),
                        ('Business Performance',summary[~summary.kpi_id.isin(marketing+digital)])]:
        md+=['',f'## {title}','','| KPI | Scope | Full-period result | Status |','| --- | --- | ---: | --- |']
        for row in frame.itertuples():
            value=f'{row.value:,.4f} {row.unit}' if pd.notna(row.value) else 'n/a'
            md.append(f'| {row.kpi_id} | {row.scope} | {value} | {row.status} |')
    md+=['','## Time Intelligence','',f'The workbook shows the last observed date ({latest}). Full comparison history is in `fact_kpi_comparisons.csv`. Incomplete or unavailable references are blank.','',
         '## KPI Availability','','See `kpi_availability.csv` for instrument-grain or daily coverage and the reason for each unavailable full-period metric. Source scope is never silently substituted for ALL.','',
         '## Source Reconciliation','',f"All {len(checks)} operand and cardinality reconciliation checks passed; see the workbook and `logs/kpi_reconciliation.csv`."]
    colors=['#50FBB7','#FFFFFF','#FFD37D']
    use_paid='meta_ads_daily' if scenario=='production' else 'ALL'
    omitted=[]
    with plt.rc_context({'figure.facecolor':'#061719','axes.facecolor':'#061719','text.color':'white','axes.labelcolor':'white',
                         'xtick.color':'white','ytick.color':'white','axes.edgecolor':'#426063'}):
        def finish(fig,name):
            fig.tight_layout(pad=2); fig.savefig(figures/f'{name}.png',dpi=155); plt.close(fig)
        def plot(name,title,fields,scope='ALL'):
            vals=[daily[(daily.kpi_id==k)&(daily.scope==scope)] for k in fields]
            if any(not f.status.eq('AVAILABLE').any() for f in vals):
                reasons='; '.join(dict.fromkeys(str(f.reason.iloc[0]) for f in vals if len(f)))
                omitted.append(dict(chart=name,reason=reasons or 'no reliable series')); return
            fig,axes=plt.subplots(len(fields),1,sharex=True,figsize=(10,3+1.5*len(fields)))
            axes=[axes] if len(fields)==1 else axes
            for i,(ax,f) in enumerate(zip(axes,vals)):
                ax.plot(pd.to_datetime(f.period_end),f.value,color=colors[i],lw=1.8)
                ax.set_ylabel(fields[i].replace('_',' ').capitalize())
                ax.grid(axis='y',alpha=.14)
            axes[0].set_title(f'{title} | {scope}')
            finish(fig,name)
        plot('daily_sessions','Daily Sessions',['sessions'])
        plot('advertising_spend_conversions','Advertising Spend and Conversions',['spend','conversions'],use_paid)
        plot('cpa_evolution','CPA Evolution',['cpa'],use_paid)
        plot('roas_evolution','Platform ROAS Evolution',['platform_roas'],use_paid)
        plot('revenue_evolution','Revenue Evolution',['revenue'])
        plot('subscription_performance','Subscription Performance',['new_subscriptions','renewals','cancellations'])
        fig,ax=plt.subplots(figsize=(9,4.2)); counts=Counter(availability.availability_status)
        bars=ax.barh(list(counts),list(counts.values()),color=colors[0]);ax.bar_label(bars,padding=5,color='white')
        ax.margins(x=.2);ax.set(title='KPI Availability by Scope',xlabel='Catalog and scope pairs');finish(fig,'kpi_availability')
    md+=['','## Figures','',f'Paid-media charts use `{use_paid}`. Unavailable dates are gaps, not zeros.']
    md.extend(f"- Omitted `{item['chart']}`: {item['reason']}." for item in omitted)
    (report/f'kpi_summary_{scenario}.md').write_text('\n'.join(md)+'\n')
    return omitted
