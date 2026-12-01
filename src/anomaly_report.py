"""Render anomaly reports using observed run data only."""
from collections import Counter

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl.styles import PatternFill, Font


def render(root,report):
    report_dir=root/'reports'; report_dir.mkdir(exist_ok=True)
    frames={key:[] for key in ('anomaly_alerts','anomaly_incidents','anomaly_evidence','detection_availability')}
    evaluation=report.get('evaluation')
    counts=[]
    for r in report['scenarios']:
        scenario=r['scenario']; base=root/'data/processed/anomalies'/scenario
        f={k:pd.read_csv(base/f'{k}.csv') for k in frames}
        f['detection_availability']=f['detection_availability'].groupby(['scenario','kpi_id','source','status'],as_index=False).size()
        for k in frames: frames[k].append(f[k])
        alerts=f['anomaly_alerts']; incidents=f['anomaly_incidents']; avail=f['detection_availability']
        counts.append(dict(scenario=scenario,alerts=len(alerts),incidents=len(incidents),kpis=len(r['monitored_kpis']),seconds=r['seconds']))
        figures=report_dir/'figures/anomalies'/scenario; figures.mkdir(parents=True,exist_ok=True)
        fig_sources=[]; omitted=[]
        with plt.rc_context({'figure.facecolor':'#061719','axes.facecolor':'#061719','text.color':'white','axes.labelcolor':'white',
                             'xtick.color':'white','ytick.color':'white','axes.edgecolor':'#426063'}):
            mint,red='#50FBB7','#FF775F'
            def finish(fig,name):
                fig.tight_layout(pad=2); fig.savefig(figures/f'{name}.png',dpi=150); plt.close(fig);fig_sources.append(name)
            def bars(items,title,filename,color=mint):
                fig,ax=plt.subplots(figsize=(10,4.7))
                if items:
                    rect=ax.barh(list(items),list(items.values()),color=color); ax.bar_label(rect,padding=5,color='white')
                    ax.margins(x=.18)
                ax.set_title(title);finish(fig,filename)
            if len(alerts):
                best=alerts.sort_values(['business_impact','date'],ascending=[False,True]).iloc[0]
                series=pd.read_csv(base/'detection_availability.csv')
                selector=lambda f:f[f.kpi_id.eq(best.kpi_id)&f.source.eq(best.source)&f.segment.eq(best.segment)]
                s=selector(series).sort_values('date'); hits=selector(alerts); x=pd.to_datetime(s.date)
                for name,title,mode in [('kpi_evolution','KPI evolution with detected anomalies','evolution'),
                     ('observed_vs_expected','Observed vs expected values','expected'),('historical_bands','Historical detection bands','band')]:
                    if (mode=='band' and s.lower_bound.notna().sum()<2) or (mode=='expected' and s.expected_value.notna().sum()<2):
                        omitted.append(f'{name}: insufficient historical chart values'); continue
                    fig,ax=plt.subplots(figsize=(10,4.5)); ax.plot(x,s.observed_value,color=mint,label='Observed')
                    ax.scatter(pd.to_datetime(hits.date),hits.observed_value,color=red,s=22,label='Alert',zorder=4)
                    if mode=='expected': ax.plot(x,s.expected_value,color='white',alpha=.8,label='Expected')
                    if mode=='band': ax.fill_between(x,s.lower_bound,s.upper_bound,color=mint,alpha=.19,label='Prior-only band')
                    ax.set_title(f'{title} | {best.kpi_id}'); ax.grid(axis='y',alpha=.15)
                    ax.legend(facecolor='#061719',labelcolor='white',frameon=False)
                    finish(fig,name)
                bars(dict(alerts.kpi_id.value_counts().head(12)), 'Alerts by KPI','anomalies_by_kpi')
                bars({key:r['severity'].get(key,0) for key in ('LOW','MEDIUM','HIGH','CRITICAL')},'Alerts by severity','anomalies_by_severity',red)
            else:
                omitted.append('KPI evolution, bands, observed vs expected, KPI and severity charts: no alerts')
            bars(dict(avail.groupby('status')['size'].sum().sort_values(ascending=False)),'Detection availability','detection_availability')
            if scenario=='evaluation' and evaluation:
                bars({'True positives':evaluation['true_positives'],'False positive proxy':evaluation['false_positives'],
                      'False negatives':evaluation['false_negatives'],'Not evaluable':evaluation['not_evaluable']},'Controlled evaluation results','evaluation_performance')
        r['charts']=fig_sources; r['chart_omissions']=omitted
        if scenario!='evaluation':
            md=[f'# Anomaly Summary | {scenario.title()}','',f"Run `{r['run_id']}`. Detector time: {r['seconds']:.3f} s.",
                f"Alerts: {r['alerts']}; consolidated incidents: {r['incidents']}.", '',
                '## Scope','',f"Monitoring profiles with evaluable KPI observations: {', '.join(r['monitored_kpis'])}.",
                f"Catalog KPIs without an evaluable profile/observation: {', '.join(r['not_evaluable_kpis'])}.",
                f"Separately evaluated cross-source relationships: {', '.join(r['cross_metrics_evaluated'])}.",'',
                '## Alert counts by severity','',*[f'- {k}: {r["severity"].get(k,0)}' for k in ('LOW','MEDIUM','HIGH','CRITICAL')],
                '', 'Candidate alerts describe deviations, not independently confirmed business problems. Natural variance and synthetic ramp-up can trigger alerts even in the clean baseline. See the evidence CSV for methods and prior samples.']
            if scenario=='baseline' and len(alerts):
                md+=['','## Clean-run alert review','']
                md.extend(f'- `{k}`: {v} alerts. Review reference spread and seasonal variation before classifying a cause.' for k,v in alerts.kpi_id.value_counts().items())
            md+=['','## Figure omissions','',*(omitted or ['None.'])]
            (report_dir/f'anomaly_summary_{scenario}.md').write_text('\n'.join(md)+'\n')
    eval_table=pd.DataFrame(evaluation['cases']) if evaluation else pd.DataFrame(columns=['anomaly_id','detected'])
    if evaluation:
        md=['# Controlled Anomaly Evaluation','',
            f"{evaluation['expected']} labeled cases; {evaluation['evaluable']} evaluable; {evaluation['true_positives']} detected.",
            f"False negatives: {evaluation['false_negatives']}. Unmatched-alert proxy: {evaluation['false_positives']}.",'',
            '| Case | KPI | Result | Delay (days) |','| --- | --- | --- | ---: |']
        for c in evaluation['cases']:
            md.append(f"| {c['anomaly_id']} | {c['kpi_id']} | {c['evaluation_reason']} | {c['detection_delay_days'] if c['detected'] else 'n/a'} |")
        md+=['',*[f'- {k}: {evaluation[k]:.6f}' if evaluation[k] is not None else f'- {k}: unavailable' for k in ('precision','recall','f1','detection_coverage')],
             '',evaluation['false_positive_definition'],'See the evaluation methodology. Do not interpret these metrics as production performance.']
        (report_dir/'anomaly_evaluation_report.md').write_text('\n'.join(md)+'\n')
    joined={k:pd.concat(v,ignore_index=True) for k,v in frames.items()}
    a=joined['anomaly_alerts']
    severity=a.groupby(['scenario','severity'],as_index=False).size()
    workbook={'Executive Summary':pd.DataFrame(counts),'Anomaly Alerts':a,'Business Incidents':joined['anomaly_incidents'],
              'Statistical Evidence':joined['anomaly_evidence'],'Severity':severity,
              'Detection Availability':joined['detection_availability'],'Evaluation Results':eval_table}
    with pd.ExcelWriter(report_dir/'anomaly_detection_report.xlsx',engine='openpyxl') as writer:
        for name,frame in workbook.items():
            frame.to_excel(writer,sheet_name=name,index=False)
            ws=writer.sheets[name];ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
            for c in ws[1]:c.fill=PatternFill('solid',fgColor='061719');c.font=Font(color='50FBB7',bold=True)
