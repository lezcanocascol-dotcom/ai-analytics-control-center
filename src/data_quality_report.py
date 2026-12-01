"""Write reporting artifacts from the same run payload as the audit logs."""
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from data_quality_engine import ISSUE_FIELDS, CORRECTION_FIELDS


def render(root, report, issues, corrections, scores):
    out=root/'reports'
    out.mkdir(parents=True,exist_ok=True)
    results=pd.DataFrame(report['sources'])
    audit=pd.DataFrame(issues,columns=ISSUE_FIELDS)
    fixes=pd.DataFrame(corrections,columns=CORRECTION_FIELDS)
    scored=pd.DataFrame(scores)
    overall=scored[scored.dimension.eq('Overall')].set_index('source').score
    severity=Counter(i['severity'] for i in issues)
    dimensions=Counter(i['quality_dimension'] for i in issues)
    workbook={
        'Executive Summary':pd.DataFrame(list({**{k:report[k] for k in ('run_id','timestamp','rule_count','issue_count','correction_count','engine_seconds')},
                                              **severity}.items()),columns=['metric','value']),
        'Quality Scores':scored,
        'Issues':audit,
        'Source Validation':results.drop(columns='balanced'),
        'Corrections':fixes,
        'Reconciliation':results[['source','input_rows','validated_rows','quarantine_rows','balanced','input_accounting','cross_source_check']],
    }
    with pd.ExcelWriter(out/'data_quality_report.xlsx',engine='openpyxl') as writer:
        for name,table in workbook.items():
            table.to_excel(writer,sheet_name=name,index=False)
            ws=writer.sheets[name]
            ws.freeze_panes='A2'
            ws.auto_filter.ref=ws.dimensions
            for c in ws[1]:
                c.fill=PatternFill('solid',fgColor='061719')
                c.font=Font(color='50FBB7',bold=True)
            for col in ws.columns:
                ws.column_dimensions[get_column_letter(col[0].column)].width=min(45,max(13,len(str(col[0].value))+3))
                for c in col[1:]:
                    if c.data_type=='f':
                        c.data_type='s'
    md=['# Data Quality Run','',f"Run `{report['run_id']}`. Engine time: {report['engine_seconds']:.4f} s (excludes output rendering).",'',
        '| Source | Input | Affected records | Validated | Quarantine | Corrections | Score | Gate | KPI eligible |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |']
    for r in results.itertuples():
        md.append(f'| {r.source} | {r.input_rows:,} | {r.affected_rows:,} | {r.validated_rows:,} | {r.quarantine_rows:,} | {r.correction_count:,} | {overall[r.source]:.4f} | {r.gate} | {r.kpi_eligible} |')
    md += ['',f"Issues: {report['issue_count']} ({severity['CRITICAL']} critical, {severity['WARNING']} warning, {severity['INFO']} info).",'',
           'Affected records are the distinct input positions referenced by warning or critical record-level findings. Missing expected slots and source-wide holds are reported separately; quarantine may therefore exceed affected records. A FAILED source is not KPI eligible, even if some of its rows passed row-level checks.', '',
           'Cross-source checks compare aligned date/campaign/country coverage, not equality of events, attributed conversions, and CRM signups. See the reconciliation worksheet for checks not run. The issue CSV is the full-fidelity audit trail.']
    (out/'data_quality_summary.md').write_text('\n'.join(md)+'\n')
    figures=out/'figures/data_quality'
    figures.mkdir(parents=True,exist_ok=True)
    bg,mint,white='#061719','#50FBB7','#FFFFFF'
    with plt.rc_context({'figure.facecolor':bg,'axes.facecolor':bg,'text.color':white,'axes.labelcolor':white,
                         'xtick.color':white,'ytick.color':white,'axes.edgecolor':'#426063'}):
        def chart(values, title, filename, colors, limit=None):
            fig,ax=plt.subplots(figsize=(9,4.4))
            names=list(values)
            vals=list(values.values())
            bar=ax.barh(names,vals,color=colors)
            ax.bar_label(bar,fmt=lambda v:f'{v:.2f}' if limit else f'{int(v)}',padding=5,color=white)
            ax.set_title(title,pad=13)
            ax.set_xlim(0,limit or max(1,max(vals,default=0)*1.25))
            ax.grid(axis='x',alpha=.13)
            ax.spines[['top','right']].set_visible(False)
            fig.tight_layout(pad=2)
            fig.savefig(figures/f'{filename}.png',dpi=180)
            plt.close(fig)
        chart(overall.to_dict(),'Quality score by source (out of 100)','scores_by_source',mint,112)
        chart(dict(dimensions.most_common()),'Logged issues by quality dimension','issues_by_dimension',mint)
        chart({k:severity[k] for k in ('CRITICAL','WARNING','INFO')},'Logged issues by severity','issues_by_severity',['#FF737C','#FFD37D',mint])
