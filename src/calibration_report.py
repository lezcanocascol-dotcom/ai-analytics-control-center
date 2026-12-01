"""Render Phase 05B reports solely from completed evidence."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl.styles import Font, PatternFill
from detector_comparison import tables_v1


def render(root,summary):
    report=root/'reports'; folder=root/'data/processed/calibration'; winner=summary['selected']
    runs={s:pd.read_csv(folder/s/'comparison_metrics.csv') for s in ('development','calibration','holdout')}
    all_metrics=pd.concat(runs.values(),ignore_index=True)
    hold=runs['holdout']; h=hold.loc[hold.detector.isin(['detector_v1',winner]) & hold.unit.eq('alert')].set_index('detector')
    matches=pd.read_csv(folder/'holdout/event_matches.csv')
    ranking=pd.read_csv(folder/'calibration/candidate_ranking.csv')
    old,new=h.loc['detector_v1'],h.loc[winner]
    reduced=1-new.volume/old.volume if old.volume else None
    summary['holdout_alert_reduction']=reduced
    stage=folder/'holdout'; v2=stage/'detector_v2'
    new_alerts=pd.read_csv(v2/'candidates.csv'); queue=pd.read_csv(v2/'actionable.csv')
    old_dir=stage/'detector_v1/data/processed/anomalies/calibration_holdout_v1'
    old_avail,old_alerts,old_incidents,_=tables_v1(old_dir)
    metrics_selected=hold.loc[hold.detector.isin(['detector_v1',winner])]
    burden=pd.DataFrame({'detector_v1':old_alerts.kpi_id.value_counts(),'detector_v2':new_alerts.kpi_id.value_counts()}).fillna(0).astype(int).sort_values('detector_v1',ascending=False)
    severity=pd.DataFrame({'detector_v1_incidents':old_incidents.severity.value_counts(),'detector_v2_queue':queue.severity.value_counts()}).fillna(0).astype(int)
    days=sorted(old_avail.date.unique()); daily=pd.DataFrame({'date':days}); daily['v2_queue']=daily.date.map(queue.date.value_counts()).fillna(0).astype(int)
    daily['v1_all_incidents']=daily.date.map(old_incidents.date.value_counts()).fillna(0).astype(int)
    fig=report/'figures/anomaly_calibration'; fig.mkdir(parents=True,exist_ok=True)
    mint,white,orange='#50FBB7','#FFFFFF','#FF916F'
    with plt.rc_context({'figure.facecolor':'#061719','axes.facecolor':'#061719','text.color':white,'axes.labelcolor':white,
                         'xtick.color':white,'ytick.color':white,'axes.edgecolor':'#426063'}):
        def save(p,name):
            p.tight_layout(pad=2);p.savefig(fig/f'{name}.png',dpi=145);plt.close(p)
        plot,ax=plt.subplots(figsize=(8,4)); bars=ax.bar(['detector_v1','detector_v2'],[old.volume,new.volume],color=[orange,mint]); ax.bar_label(bars,color=white,padding=3)
        ax.margins(y=.16);ax.set_title('Holdout candidate alerts | before vs after'); save(plot,'alert_volume_before_after')
        for cols,title,fname in [(['precision','recall','f1'],'Alert-level precision proxy, recall and F1','precision_recall_f1'),
                                (['coverage'],'Holdout detection coverage','detection_coverage')]:
            plot,ax=plt.subplots(figsize=(8,4)); positions=range(len(cols)); width=.32
            for i,r in enumerate((old,new)):
                bars=ax.bar([j+(i-.5)*width for j in positions],[100*r[k] for k in cols],width,color=[orange,mint][i],label=f'detector_v{i+1}')
                ax.bar_label(bars,fmt='%.1f%%',color=white,padding=3)
            ax.set(xticks=list(positions),xticklabels=cols,ylim=(0,115),title=title,ylabel='Percent')
            ax.legend(frameon=False,labelcolor=white);save(plot,fname)
        plot,ax=plt.subplots(figsize=(10,6)); b=burden.head(12).iloc[::-1]; positions=range(len(b))
        ax.barh([p-.18 for p in positions],b.detector_v1,.34,color=orange,label='detector_v1')
        ax.barh([p+.18 for p in positions],b.detector_v2,.34,color=mint,label='detector_v2')
        ax.set(yticks=list(positions),yticklabels=b.index,title='Holdout alerts by KPI | top 12 by original volume');ax.legend(frameon=False,labelcolor=white);save(plot,'alerts_by_kpi')
        plot,ax=plt.subplots(figsize=(10,4)); ax.plot(pd.to_datetime(daily.date),daily.v2_queue,color=mint,lw=1.6)
        ax.set(title='Holdout daily actionable episodes | detector_v2',ylabel='Episodes');ax.grid(axis='y',alpha=.16);save(plot,'daily_actionable_volume')
        hits=matches.loc[matches.detector.eq(winner)&matches.unit.eq('alert')&matches.matched_id.notna()]
        if len(hits):
            examples=new_alerts.loc[new_alerts.candidate_id.isin(hits.matched_id)].sort_values('priority',ascending=False).head(3)
            plot,axes=plt.subplots(len(examples),1,figsize=(10,2.7*len(examples)),squeeze=False)
            availability=pd.read_csv(v2/'availability.csv')
            for i,r in enumerate(examples.itertuples()):
                ax=axes[i][0]; s=availability.loc[availability.source.eq(r.source)&availability.segment.eq(r.segment)&availability.kpi_id.eq(r.kpi_id)].sort_values('date')
                x=pd.to_datetime(s.date); ax.plot(x,s.observed,color=mint,label='Observed');ax.plot(x,s.expected,color=white,alpha=.7,label='Prior expectation')
                ax.scatter(pd.to_datetime([r.date]),[r.observed],color=orange,zorder=4,label='Matched event')
                ax.set_title(f'{r.kpi_id} | {r.source}');ax.legend(frameon=False,labelcolor=white,loc='upper left')
            save(plot,'observed_vs_expected')
    workbook={'Holdout Metrics':metrics_selected,'All Split Metrics':all_metrics,'Calibration Ranking':ranking,'Holdout Matches':matches,
              'Daily Review Volume':daily,'Alerts by KPI':burden.reset_index(names='kpi_id'),'Incident Severity':severity.reset_index(names='severity')}
    with pd.ExcelWriter(report/'detector_comparison.xlsx',engine='openpyxl') as w:
        for name,f in workbook.items():
            f.to_excel(w,sheet_name=name,index=False); ws=w.sheets[name];ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
            for c in ws[1]:c.fill=PatternFill('solid',fgColor='061719');c.font=Font(color='50FBB7',bold=True)
    fmt=lambda f:f'{f:.2%}' if pd.notna(f) else 'n/a'
    m=['# Frozen Holdout Evaluation','','Both detectors consumed the same authorized Phase 04 inputs generated from the independent synthetic split.','',
       '| Detector | Unit | Volume | TP | FP proxy | FN | Evaluable | Precision proxy | Recall | F1 | Coverage |',
       '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for r in metrics_selected.itertuples():
        m.append(f'| {r.detector} | {r.unit} | {r.volume} | {r.true_positives} | {r.false_positives} | {r.false_negatives} | {r.evaluable}/{r.expected} | {fmt(r.precision)} | {fmt(r.recall)} | {fmt(r.f1)} | {fmt(r.coverage)} |')
    p=summary['holdout']['variants'][0]
    m+=['',f"Alert reduction: {fmt(reduced)}. Reviews: {p['actionable']} total, mean {p['daily_mean']:.2f} per day, peak {p['daily_peak']}. Critical episodes preserved: {p['critical_preserved']}/{p['critical_incidents']}.",
        'A review target is not a minimum quota. Unmatched outputs are protocol proxies, not verified false alarms. All results relate to the synthetic model.',
        '', '## Frozen holdout alert-level target checks','']
    for key,value,target,op in [('Alert reduction',reduced,.95,'>'),('Recall',new.recall,.90,'>='),('Precision proxy',new.precision,.80,'>='),('F1',new.f1,.85,'>='),('Coverage',new.coverage,.90,'>=')]:
        passes=value>target if op=='>' else value>=target
        m.append(f'- {key}: {fmt(value)} ({op} {fmt(target)} target, {"met" if passes else "not met"}).')
    m+=['','See the comparison workbook for scenario, shared-scope, episode, and queue comparisons.']
    (report/'holdout_evaluation_report.md').write_text('\n'.join(m)+'\n')
    lines=['# Anomaly Calibration Summary','',f'Chosen candidate: `{winner}`. Any candidate met both preselection bounds: {summary["any_meets_constraints"]}.','',
        '## Detector v1 diagnostic','',f"{summary['diagnostics']['native_alerts']} of {summary['diagnostics']['alerts']} clean alerts were at native grain. There were {summary['diagnostics']['consecutive_same_stream']} consecutive repeats on the same stream and {summary['diagnostics']['alert_rows_with_multiple_evidence']} multi-evidence rows. V1 already deduplicates methods within a row, not adjacent dates. Alert evidence windows did not include the current date.",
        'V1 accepts an OR of statistical, business and paired checks. Frequent common evidence includes ROAS_SHIFT, same_weekday, and percentage_change. That confirms redundant alert opportunities, not a bug in the join grain. Candidate floors and a selective one-method-per-KPI policy reduce the number of simultaneous triggers.','',
        '## Calibration ranking','', '| Candidate | Incidents | Evaluable cases | Detected | Incident F1 | Daily review mean |', '| --- | ---: | ---: | ---: | ---: | ---: |']
    for r in ranking.itertuples():
        lines.append(f'| {r.detector} | {r.volume} | {r.evaluable}/{r.expected} | {r.true_positives} | {fmt(r.f1)} | {r.daily_mean:.2f} |')
    lines+=['','No threshold changes followed holdout evaluation. See [holdout results](holdout_evaluation_report.md).']
    (report/'anomaly_calibration_summary.md').write_text('\n'.join(lines)+'\n')
