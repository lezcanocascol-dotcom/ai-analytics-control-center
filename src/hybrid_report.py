"""Render frozen comparison workbook, narrative, and chart set."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl.styles import PatternFill,Font


def render(root,audit,tables):
    m,matches,crit,common=tables; folder=root/'data/processed/hybrid/holdout'; reports=root/'reports'
    winner='detector_v3_'+audit['selected']; order=['detector_v1','detector_v2',winner]
    rename={key:f'v{i+1}' for i,key in enumerate(order)}
    incident=m.loc[m.unit.eq('incident')].set_index('detector').reindex(order)
    critical=crit.loc[crit.scope.eq('critical_labels_incident')].set_index('detector').reindex(order)
    daily=pd.DataFrame({rename[k]:pd.read_csv(folder/f'daily_{k}.csv').set_index('date').reviews for k in order})
    workload=pd.DataFrame(audit['holdout']['burden']).T.reset_index(names='detector')
    rank=pd.read_csv(root/'data/processed/hybrid/calibration/rank.csv')
    sheets={'Comparison':m,'Critical Cases':crit,'Common Cases':common,'Holdout Matches':matches,'Workload':workload,
        'Daily Reviews':daily.reset_index(),'Calibration Ranking':rank,'V2 Diagnosis':pd.read_csv(root/'data/processed/hybrid/v2_stage_diagnostic.csv')}
    with pd.ExcelWriter(reports/'detector_v1_v2_v3_comparison.xlsx',engine='openpyxl') as w:
        for name,frame in sheets.items():
            frame.to_excel(w,sheet_name=name,index=False); ws=w.sheets[name];ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
            for c in ws[1]:c.fill=PatternFill('solid',fgColor='061719');c.font=Font(color='50FBB7',bold=True)
    fig=reports/'figures/hybrid_detection';fig.mkdir(parents=True,exist_ok=True)
    colors=['#FF916F','#FAEDB3','#50FBB7']
    with plt.rc_context({'figure.facecolor':'#061719','axes.facecolor':'#061719','text.color':'white','axes.labelcolor':'white',
                         'xtick.color':'white','ytick.color':'white','axes.edgecolor':'#426063'}):
        def finish(f,name):f.tight_layout(pad=2);f.savefig(fig/f'{name}.png',dpi=145);plt.close(f)
        def bars(table,title,name,pct=False):
            f,ax=plt.subplots(figsize=(9,4.7)); width=.25; xs=list(range(len(table.columns)))
            for i,k in enumerate(order):ax.bar([x+(i-1)*width for x in xs],table.loc[k].values*(100 if pct else 1),width,color=colors[i],label=rename[k])
            ax.set(xticks=xs,xticklabels=table.columns,title=title)
            if pct:ax.set_ylabel('Percent');ax.set_ylim(0,115)
            ax.legend(frameon=False,labelcolor='white');finish(f,name)
        bars(incident[['precision','recall','f1']],'Holdout incident metrics','precision_recall_f1',True)
        bars(incident[['coverage','all_case_detection']],'Evaluable coverage and all-case detection','coverage',True)
        burden=workload.set_index('detector').reindex(order)
        bars(burden[['candidates','incidents','actionable']],'Candidate, consolidated and review volume','candidates_and_review')
        bars(critical[['true_positives','false_negatives']],'High or critical labeled anomalies','critical_detection')
        f,ax=plt.subplots(figsize=(10,4));
        for i,k in enumerate(daily.columns):ax.plot(pd.to_datetime(daily.index),daily[k],color=colors[i],label=k,alpha=.88)
        ax.legend(frameon=False,labelcolor='white');ax.set_title('Daily human review burden (v1: full incident log)');finish(f,'daily_review')
        cases=incident[['true_positives','false_negatives']].assign(not_evaluable=incident.expected-incident.evaluable)
        bars(cases,'Detected, missed and not evaluable cases','outcomes')
        hit=matches.loc[matches.detector.eq(winner)&matches.unit.eq('alert')&matches.matched_id.notna()]
        if len(hit):
            a=pd.read_csv(folder/'detector_v3/candidates.csv'); data=pd.read_csv(folder/'detector_v3/availability.csv')
            selected=a.loc[a.candidate_id.isin(hit.matched_id)].sort_values('priority',ascending=False).head(2)
            f,axes=plt.subplots(len(selected),1,figsize=(10,3*len(selected)),squeeze=False)
            for ax,row in zip(axes[:,0],selected.itertuples()):
                s=data.loc[data.kpi_id.eq(row.kpi_id)&data.source.eq(row.source)&data.segment.eq(row.segment)]
                x=pd.to_datetime(s.date);ax.plot(x,s.observed,color=colors[2],label='Observed');ax.plot(x,s.expected,color='white',label='Prior expectation')
                ax.scatter(pd.to_datetime([row.date]),[row.observed],color=colors[0],zorder=4,label='Matched event')
                ax.set_title(f'{row.kpi_id} | {row.source}');ax.legend(frameon=False,labelcolor='white')
            finish(f,'historical_examples')
    fmt=lambda f:f'{f:.2%}' if pd.notna(f) else 'n/a'
    md=['# Final Hybrid Holdout Evaluation','','All versions consumed the same authorized new KPI inputs. Unmatched outputs are a protocol proxy, not verified false alarms.','',
        '| Detector | Unit | Volume | TP | FP proxy | FN | Precision | Recall | F1 | Coverage | All-case hit fraction |',
        '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for r in m.itertuples():md.append(f'| {r.detector} | {r.unit} | {r.volume} | {r.true_positives} | {r.false_positives} | {r.false_negatives} | {fmt(r.precision)} | {fmt(r.recall)} | {fmt(r.f1)} | {fmt(r.coverage)} | {fmt(r.all_case_detection)} |')
    md+=['','See the workbook and CSVs for critical-label, common-cohort, workload, delay, and per-event assessments.','',
         '## Detector v3 experimental targets at incident level','']
    r=incident.loc[winner]
    for k,target in [('precision',.8),('recall',.9),('f1',.85),('coverage',.9)]:md.append(f'- {k}: {fmt(r[k])} versus {fmt(target)} target ({"met" if r[k]>=target else "not met"}).')
    md+=['','This is a synthetic experiment. Workload is retrospective and severity is heuristic. The evidence supports portfolio demonstration and supervised research, not unattended operational deployment.']
    (reports/'final_holdout_evaluation.md').write_text('\n'.join(md)+'\n')
    lines=['# Hybrid Detector Summary','',f'Selected variant: `{audit["selected"]}`. Frozen before holdout generation.','',
        f'Historical v2 loss stages: `{audit["v2_diagnostic"]}`. Neither consolidation nor queue limits removed a matched historical v2 case.','',
        'Statistical and independent business signals are saved separately. Candidate evidence remains available even when incidents are grouped or not sent to review.',
        'See [frozen holdout](final_holdout_evaluation.md) and [workbook](detector_v1_v2_v3_comparison.xlsx).']
    (reports/'hybrid_detector_summary.md').write_text('\n'.join(lines)+'\n')
