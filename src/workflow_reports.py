"""Render Markdown, structured JSON, standalone HTML, Excel, and an unsent notification."""
import csv
from html import escape
from pathlib import Path
import pandas as pd
from openpyxl.styles import PatternFill,Font
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from html_report_builder import page,table
from workflow_state import load,put


def read_issues(path,day):
    with path.open(newline='',encoding='utf-8') as f:
        return [{k:r[k] for k in ('issue_id','source','severity','rule_id','affected_date','recommended_action')} for r in csv.DictReader(f)
                 if not r['affected_date'] or r['affected_date']<=day]


def generate(folder,audit,cfg,interpretation=None):
    weekly=audit['reporting_mode']=='weekly';start=audit['reporting_period']['start']; day=audit['analysis_date']
    title=('Weekly' if weekly else 'Daily')+' Business Review · '+day
    score=load(folder/'scorecard.json'); priority=load(folder/'priority_register.json'); pkg=load(folder/'evidence_package.json')
    qual=read_issues(folder/'quality_issues.csv',day)
    inc=pd.read_csv(folder/'detector/incidents.csv').fillna(''); incidents=inc.loc[inc.date.le(day)&inc.end_date.ge(start)].to_dict('records')
    clear=[r for r in score if r['status']=='AVAILABLE']; critical=[r for r in priority if r['severity']=='CRITICAL']
    summary=f'Synthetic {audit["scenario"]} snapshot, {start} through {day}. Data status: {audit["execution_status"]}. {len(clear)} available KPI/scope records; {len(critical)} critical prioritized episodes overlap the period. None are human-confirmed.'
    trend={}
    for q in qual:
        d=q['affected_date'] or 'Undated / run-level'
        trend[(d,q['source'])]=trend.get((d,q['source']),0)+1
    append=[{'date':d,'source':s,'issue_count':n} for (d,s),n in sorted(trend.items())]
    sections={
      'Executive Summary':[['Summary',summary]],
      'KPI Scorecard and Previous Period':[[r['kpi_id'],r['scope'],r['current_value'],r['previous_value'],r['absolute_change'],r['unit'],r['status'],r['reason']] for r in score],
      'Source Availability':[[k,v] for k,v in audit['source_availability'].items()],
      'Data Quality Incidents':[[r[k] for k in ('issue_id','source','severity','rule_id','affected_date','recommended_action')] for r in qual],
      'Data Quality History':[[r['date'],r['source'],r['issue_count']] for r in append],
      'Performance Anomalies':[[r['incident_id'],r['kpi_id'],r['source'],r['severity'],r['duration_days'],r['date'],r['end_date'],r['status']] for r in incidents],
      'Priority Investigations':[[r['incident_id'],r['source'],r['kpi_id'],r['severity'],r['queue_reason']] for r in priority],
      'Business Recommendations':[['Deterministic check','Reconcile blocked or incomplete sources; review KPI scope and verify priority episodes against their source exports. Do not execute changes.']],
      'Evidence References':[[r['evidence_id'],v['path'],str(v['key'])] for r in pkg['evidence'] for v in r['references']],
      'Human Review':[['Deadline','No approval assumed. Review factual meaning, operational significance, hypotheses and any next action.'],['Detector','Experimental heuristic severity, low synthetic protocol precision.']],
      'Execution Metadata':[[k,str(audit[k])] for k in ('run_id','analysis_date','execution_date','started_at','scenario','reporting_mode','timezone','execution_status','release_status','ai_validation_status')]
    }
    if weekly:sections['Persistent and Open Episodes']=[[r['incident_id'],r['kpi_id'],r['duration_days'],r['status']] for r in incidents if r['duration_days']>1 or r['status']=='OPEN']
    if interpretation:
        sections['AI Draft: Verified Claims']=[[r['finding_id'],r['statement'],', '.join(r['evidence_ids'])] for r in interpretation['verified_findings']]
        sections['AI Draft: Hypotheses, Not Findings']=[[r['statement'],r['missing_information']] for r in interpretation['hypotheses']]
        sections['AI Draft: Proposed Investigations']=[[r['action'],r['suggested_team']] for r in interpretation['recommended_actions']]
    else:sections['AI Interpretation']=[['Unavailable',str(audit['ai_validation_status'])+'; deterministic report only.']]
    headers={'KPI Scorecard and Previous Period':['KPI','Scope','Current','Previous','Change','Unit','Status','Reason'],
      'Performance Anomalies':['ID','KPI','Source','Severity','Days','First','Latest','Detector status'],
      'Data Quality Incidents':['ID','Source','Severity','Rule','Date','Recommended check'],'Priority Investigations':['ID','Source','KPI','Severity','Why queued'],
      'Evidence References':['Evidence','File','Key'],'Data Quality History':['Date','Source','Issue count'],'Persistent and Open Episodes':['ID','KPI','Days','Detector state'],
      'AI Draft: Verified Claims':['ID','Finding','Evidence'],'AI Draft: Hypotheses, Not Findings':['Hypothesis','Missing'],'AI Draft: Proposed Investigations':['Action','Suggested team']}
    prefix=folder/'deliverables';prefix.mkdir(exist_ok=True)
    dash=lambda row:'| '+' | '.join(('Unavailable' if x is None else str(x)).replace('|','\\|').replace('\n',' ') for x in row)+' |'
    md=['# '+title]; html=[]
    for name,rows in sections.items():
        head=headers.get(name,['Item','Detail']);md+=['','## '+name,'',dash(head),dash(['---']*len(head)),*[dash(x) for x in rows]]
        html.append((name,table(head,rows)))
    (prefix/'report.md').write_text('\n'.join(md)+'\n',encoding='utf-8');(prefix/'report.html').write_text(page(title,html,cfg),encoding='utf-8')
    put(prefix/'report.json',dict(title=title,metadata={k:audit[k] for k in ('run_id','analysis_date','execution_date','timezone','scenario','reporting_period','execution_status','release_status')},
          executive_summary=summary,scorecard=score,quality=qual,quality_history=append,incidents=incidents,priority=priority,critical_count=len(critical),ai=interpretation,human_review_required=True))
    with pd.ExcelWriter(prefix/'report.xlsx',engine='openpyxl') as w:
        for i,(name,rows) in enumerate(sections.items(),1):
            head=headers.get(name,['Item','Detail']); sheet=f'{i:02} {name}'[:31].replace(':','')
            def safe(v):
                if isinstance(v,str):
                    v=ILLEGAL_CHARACTERS_RE.sub('',v)
                    if v.startswith(('=','+','-','@')):return "'"+v
                return v
            pd.DataFrame([[safe(v) for v in row] for row in rows],columns=head).to_excel(w,sheet_name=sheet,index=False)
            ws=w.sheets[sheet];ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
            for c in ws[1]:c.fill=PatternFill('solid',fgColor='061719');c.font=Font(color='50FBB7',bold=True)
    (prefix/'email_summary_unsent.md').write_text(f'# Unsent email summary\n\nReporting date: {day}\n\n{summary}\n\nSource availability: {audit["source_availability"]}\n\nReport: report.html (same folder). Human review required.\n',encoding='utf-8')
    return [str(p.relative_to(folder)) for p in sorted(prefix.iterdir())]
