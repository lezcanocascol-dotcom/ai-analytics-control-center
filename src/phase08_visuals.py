"""Generate diagrams and evidence-backed graphics; never fabricate screenshots."""
from pathlib import Path
import textwrap
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from evidence_builder import ROOT
from workflow_state import load

BG='#061719'; PANEL='#10312C'; MINT='#50FBB7'; WHITE='#FFFFFF'; WARN='#FFB86B'; RED='#FF7076'


def frame(title,subtitle):
    f,ax=plt.subplots(figsize=(13,7.3),facecolor=BG);f.subplots_adjust(top=.77,bottom=.18,left=.11,right=.93);ax.set_facecolor(PANEL)
    f.text(.075,.935,'DATOS CON CRITERIO  /  AI DATA ANALYST AGENT',color=MINT,fontsize=11,weight='bold')
    f.text(.075,.866,title,color=WHITE,fontsize=24,weight='bold');f.text(.075,.82,subtitle,color='#CBE9E0',fontsize=11)
    f.text(.075,.048,'PHASE 08  /  SYNTHETIC DATA  /  HUMAN REVIEW REQUIRED',color='#CBE9E0',fontsize=10)
    for spine in ax.spines.values():spine.set_color(PANEL)
    ax.tick_params(colors=WHITE);ax.xaxis.label.set_color(WHITE);ax.yaxis.label.set_color(WHITE)
    return f,ax


def save(f,folder,name):
    p=ROOT/'assets'/folder;p.mkdir(parents=True,exist_ok=True)
    f.savefig(p/f'{name}.png',dpi=180,facecolor=BG);f.savefig(p/f'{name}.svg',facecolor=BG);plt.close(f)


def diagram(folder,name,title,subtitle,nodes):
    f,ax=frame(title,subtitle);ax.axis('off'); positions=[(.09,.70),(.53,.70),(.09,.37),(.53,.37),(.09,.04),(.53,.04)]
    for i,((x,y),(label,desc)) in enumerate(zip(positions,nodes),1):
        ax.add_patch(plt.Rectangle((x-.015,y-.02),.39,.24,color=PANEL,ec='#295851',linewidth=1));ax.text(x+.015,y+.14,f'{i:02}  {label}',fontsize=13,color=MINT,weight='bold');ax.text(x+.015,y+.035,'\n'.join(textwrap.wrap(desc,42)),fontsize=11,color=WHITE,linespacing=1.35)
    save(f,folder,name)


def bars(name,title,subtitle,labels,values,unit='records'):
    f,ax=frame(title,subtitle);colors=[MINT,WARN,RED,'#B3E5D7']; b=ax.bar(labels,values,color=[colors[i%4] for i in range(len(values))],width=.58)
    ax.bar_label(b,labels=[f'{x:,.2f}' if isinstance(x,float) else f'{x:,}' for x in values],color=WHITE,padding=5);ax.margins(y=.18);ax.set_ylabel(unit);ax.grid(axis='y',alpha=.16)
    save(f,'infographics',name)


def main():
    diagram('branding','brand_palette','Visual identity','Portfolio brand palette',[(MINT,'Primary accent'),(BG,'Main background'),(PANEL,'Secondary background'),(WHITE,'Text'),(WARN,'Warning'),(RED,'Critical')])
    diagrams={
      'project_overview':('Project overview',[('Ingest','Synthetic business sources'),('Validate','Quality checks and source gate'),('Compute','Deterministic KPI engines'),('Detect','Experimental statistical signals'),('Interpret','Nod reads authorized evidence'),('Review','Humans decide and approve')]),
      'data_generation_architecture':('Synthetic data generation',[('Configuration','Seed and calendar'),('Reference dimensions','Campaigns, channels and dates'),('Source simulation','GA4, advertising and CRM'),('Controlled injection','Alter raw business observations'),('Independent labels','Keep evaluation metadata separate'),('Reproduction','Validate row counts and checksums')]),
      'data_quality_architecture':('Data quality gate',[('Inputs','Read source CSVs and reference keys'),('Validate','Schema, integrity and coverage'),('Report','Findings plus quarantine'),('Gate','Critical blockers prevent KPI use'),('Authorize','Pass or pass with warnings'),('Audit','Trace status and findings by source')]),
      'kpi_engine_architecture':('KPI calculation',[('Authorize','Read quality-approved sources'),('Grain','Build source-specific facts'),('Catalog','Definitions and operands'),('Calculate','Derive period values with coverage checks'),('Compare','Day and week references'),('Publish draft','Retain explicit unavailable states')]),
      'anomaly_detection_architecture':('Versioned anomaly detection',[('V1','Original multi-method detector'),('V2','KPI-specific materiality and calibration'),('V3','Hybrid prototype'),('Freeze','Preserve configurations and results'),('Evaluate','Use synthetic held-out labels'),('Limit','Not validated for autonomous operation')]),
      'hybrid_detector_architecture':('Hybrid detector V3',[('Historical window','Use only earlier observations'),('Signals','Statistical and business paths'),('Evidence','Check exposure and effect'),('Episodes','Consolidate exact streams'),('Review queue','Keep all critical classifications'),('Audit','Distinguish severity from confirmation')]),
      'ai_interpretation_architecture':('AI interpretation',[('Evidence','Hash compact authorized facts'),('Handoff','Share with Nod, not raw records'),('Interpret','Use existing ChatGPT connection'),('Validate','Validate typed claims and citations'),('Fallback','Keep deterministic report if needed'),('Review','Human checks meaning and next steps')]),
      'workflow_orchestration':('Workflow orchestration',[('Historical cutoff','Stage source rows through analysis date'),('Quality gate','Preserve blocked and incomplete states'),('KPIs and detector','Calculate and prioritize'),('Evidence handoff','Optional separate interpretation'),('Report','Local HTML, Excel, JSON and Markdown'),('Registry','Idempotency, events and reviews')])}
    for name,(title,nodes) in diagrams.items():diagram('architecture',name,title,'Architecture diagram · not a screenshot',nodes)
    diagram('github','repository_cover','AI Data Analyst Agent','Portfolio cover concept · not published',diagrams['project_overview'][1])
    diagram('github','project_roadmap','Project roadmap','Delivered phases and future work',[('Phases 01–02','Environment and synthetic exports'),('Phases 03–04','Quality and KPI engines'),('Phases 05–05C','Comparison of three detector versions'),('Phases 06–07','Interpretation and orchestration'),('Phase 08','Benchmarks, visuals and data contracts'),('Phase 09','Interactive application not started')])
    syn=load(ROOT/'logs/data_generation_log.json');bars('synthetic_data_summary','Synthetic source snapshots','Source: Phase 02 data generation log',['Clean','Raw'],[syn['total_clean'],syn['total_raw']])
    dq=load(ROOT/'logs/data_quality_run.json')['sources'];bars('data_quality_results','Quality gate outputs','Source: Phase 03 source manifest',['Validated','Quarantined'],[sum(s['validated_rows'] for s in dq),sum(s['quarantine_rows'] for s in dq)])
    k=load(ROOT/'logs/kpi_engine_run.json')['scenarios'];bars('kpi_availability','KPI availability by scenario','Source: Phase 04; available somewhere vs complete horizon',['Production / any','Production / full','Baseline / any','Baseline / full'],[k[0]['calculated_unique_kpis'],k[0]['full_period_available_kpis'],k[1]['calculated_unique_kpis'],k[1]['full_period_available_kpis']],'KPIs')
    h=load(ROOT/'logs/anomaly_calibration_run.json')['holdout']; bars('detector_v1_v2_comparison','V1 and V2 alert burden','Source: Phase 05B synthetic holdout',['V1','V2'],[int(pd.read_csv(ROOT/'data/processed/calibration/holdout/comparison_metrics.csv').query("detector == 'detector_v1' and unit == 'alert'").iloc[0].volume),h['variants'][0]['candidates']],'candidates')
    m=pd.read_csv(ROOT/'data/processed/hybrid/holdout/metrics.csv'); rec=m.loc[m.unit.eq('incident')].set_index('detector');bars('detector_v1_v2_v3_comparison','V1, V2 and V3 holdout recall','Source: Phase 05C; evaluable incidents, not operational accuracy',['V1','V2','V3'],[float(100*rec.loc[x,'recall']) for x in ('detector_v1','detector_v2','detector_v3_sensitive')],'% recall')
    ai=load(ROOT/'logs/ai_reliability_results.json')['totals'];bars('ai_validation_results','AI responses checked','Source: Phase 08 real Nod attempts; human review pending',['Accepted draft','Rejected'],[ai['accepted'],ai['rejected']],'responses')
    b=load(ROOT/'logs/benchmark_run.json')['summary'];bars('workflow_performance','Workflow median wall time','Source: Phase 08; five fresh trials each, no AI or replay',['Daily','Weekly'],[b[x]['wall_seconds']['median'] for x in ('daily','weekly')],'seconds')
    scale=load(ROOT/'logs/scalability_results.json');bars('scalability_benchmark','Scalability on independent synthetic datasets','Source: Phase 08; actual input rows, varied date and scope',['{:,}'.format(r['input_rows']) for r in scale],[r['wall_seconds'] for r in scale],'seconds')
    diagram('infographics','project_limitations','Readiness and limits','Source: detector evaluation, AI validation and workflow audit',[('Precision proxy','V3 held-out incident precision near half of one percent'),('Human review','Severity is not confirmation'),('Synthetic data','No external validation'),('Scheduling','Independent task tested, timer dispatch untested'),('Time savings','Pending matched human measurements'),('Use','Portfolio and supervised experiments only')])


if __name__=='__main__':main()
