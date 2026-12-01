"""Accessible UI components, without recomputing business KPIs."""
import html
import pandas as pd
import altair as alt
import streamlit as st
from dashboard.components.ui import choose, ranges, export, table, fmt

COLORS=['#50FBB7','#AEC9C4','#FFB86B','#FF7076']
# Direction is a cue for investigation, not a judgment or a causal claim.
PREFERENCE={**dict.fromkeys(['revenue','platform_roas','conversions','new_subscriptions','renewals'],'higher'),
            **dict.fromkeys(['cpa','cpc','cac','cancellations','churn_rate'],'lower'),
            **dict.fromkeys(['spend','sessions','ctr'],'neutral')}
LABELS={'period_end':'Date','date':'Date','observed':'Observed','expected':'Expected','value':'Reported value',
        'wall_seconds':'Total elapsed','engine_seconds':'Deterministic workflow','trial':'Trial',
        'input_rows':'Input records','peak_rss_mib':'Peak RSS','plot_value':'Value'}


def display_label(key):return LABELS.get(key,key.replace('_',' ').capitalize())

def palette():
    st.html('''<style>
    :root{color-scheme:dark;--dcc-accent:#50FBB7;--dcc-bg:#061719;--dcc-panel:#10312C;--dcc-muted:#AEC9C4;--dcc-border:#24574B}
    .stMainBlockContainer{padding:2.55rem clamp(1rem,3vw,3rem) 2rem;max-width:1600px}
    [data-testid="stSidebar"]{border-right:1px solid var(--dcc-border)}
    [data-testid="stSidebarNavLink"][aria-current="page"]{border-left:3px solid var(--dcc-accent);background:var(--dcc-panel)}
    [data-testid="stMetric"]{background:#10312C;border-radius:10px;border-color:#24574B;padding:.7rem .75rem;min-height:6.25rem}
    [data-testid="stMetricValue"]{font-size:clamp(1.15rem,2.1vw,1.9rem)}
    [data-testid="stCaptionContainer"]{color:#AEC9C4}
    h2{font-size:clamp(1.45rem,2vw,2rem)!important;padding-top:.12rem!important}
    h3{font-size:1.04rem!important;padding-top:.35rem!important}
    .dcc-kicker{color:#AEC9C4;font-size:.74rem;text-transform:uppercase;letter-spacing:.11em;font-weight:650}
    .dcc-top{border-bottom:1px solid #24574B;padding:.1rem 0 .45rem;margin-bottom:.3rem;color:#FFF;font-weight:700;font-size:1.13rem}
    .dcc-context{display:flex;flex-wrap:wrap;gap:.45rem 1rem;margin:.1rem 0 .65rem;padding:.54rem .7rem;border:1px solid #24574B;border-radius:8px;color:#AEC9C4;background:#10312C;font-size:.78rem}
    .dcc-context strong{color:#FFF}.dcc-state{font-weight:700}.dcc-state.ok{color:#50FBB7}.dcc-state.warn{color:#FFB86B}.dcc-state.bad{color:#FF7076}
    @media(max-width:850px){.stMainBlockContainer{padding:2.6rem .8rem 1rem}.dcc-context{font-size:.72rem}}
    </style>''')


def state_tone(status):
    if status in ('FAILED','AI_VALIDATION_FAILED','UNAVAILABLE','REJECTED','BLOCKED'):return 'bad'
    if status in ('PARTIAL_SUCCESS','PASSED_WITH_WARNINGS','INCOMPLETE_PERIOD','HUMAN_REVIEW_REQUIRED'):return 'warn'
    if status in ('SUCCESS','AVAILABLE','PASSED','REUSED'):return 'ok'
    return 'neutral'


def context(scenario,day,period,status,rid):
    esc=html.escape
    parts=[('Scenario',scenario),('Analysis date',day),('Reporting period',period),('Execution',status),('Run',rid)]
    st.html('<div class="dcc-context">'+''.join(f'<span>{esc(k)}: <strong class="dcc-state {state_tone(v) if k=="Execution" else "neutral"}">{esc(v)}</strong></span>' for k,v in parts)+'</div>')


def kpi_card(container,record,definition):
    k=definition.get('kpi_id',record.get('kpi_id',''));status=record.get('status','UNAVAILABLE');unit=record.get('unit') or definition.get('unit') or ''
    available=status=='AVAILABLE'; cv=record.get('current_value') if available else None
    delta=record.get('absolute_change') if available else None; pct=record.get('percentage_change') if available else None
    pref=PREFERENCE.get(k,'neutral');tone={'higher':'normal','lower':'inverse','neutral':'off'}[pref]
    if delta is not None and pd.isna(delta):delta=None
    def value(x):return f'{x:,.2%}' if k in ('ctr','churn_rate','engagement_rate') else f'{x:,.2f}×' if k=='platform_roas' else fmt(x,unit)
    s=None if delta is None else ('+' if delta>0 else '')+value(delta)+(f' · {pct:+.1%}' if pct is not None and pd.notna(pct) else '')
    container.metric(definition.get('kpi_name',display_label(k)),value(cv) if cv is not None else 'N/A',delta=s,delta_color=tone,
        delta_arrow='off' if pref=='neutral' else 'auto',border=True,help=definition.get('business_definition'),delta_description='vs prior period')
    container.caption(f"{record.get('scope','ALL')} · {unit or 'unit unspecified'} · {status.replace('_',' ').title()}")
    if not available:container.caption(record.get('reason') or 'No authorized value at this scope.')


def pills(frame,x,y,*,unit='',labels=None,key=None):
    if frame.empty or not any(c in frame and frame[c].notna().any() for c in y):st.info('No authorized numeric values for this selection.');return
    d=frame[[x,*y]].melt(id_vars=[x],value_vars=y,var_name='Measure',value_name='Chart amount')
    d['Measure']=d.Measure.map(lambda name:(labels or {}).get(name,display_label(name)))
    temporal=('date' in x or x=='period_end');typ='temporal' if temporal else 'quantitative' if pd.api.types.is_numeric_dtype(d[x]) else 'nominal';
    xargs={'axis':alt.Axis(tickMinStep=1,format='d',labelColor='#AEC9C4')} if x=='trial' else {'axis':alt.Axis(labelColor='#AEC9C4')}
    legend=alt.Legend(labelColor='#AEC9C4',orient='bottom') if len(y)>1 else None
    spec=alt.Chart(d).mark_line(point=True,invalid='break-paths-show-domains').encode(
        x=alt.X(x,type=typ,title=display_label(x),**xargs),y=alt.Y('Chart amount:Q',title=unit or ('Value' if len(y)>1 else display_label(y[0])),scale=alt.Scale(zero=False)),
        color=alt.Color('Measure:N',title=None,legend=legend,scale=alt.Scale(range=COLORS)),tooltip=[alt.Tooltip(x,type=typ,title=display_label(x)),alt.Tooltip('Measure:N'),alt.Tooltip('Chart amount:Q',title=unit or 'Value',format=',.3~f')]).properties(height=185 if st.session_state.get('_premium_ui') else 225).interactive()
    st.altair_chart(spec,width='stretch',key=key)


def bars(frame,category,quantity,*,label='Records',key=None,color=None):
    if frame.empty:st.caption('No records for this chart.');return
    domains={'severity':(['LOW','MEDIUM','HIGH','CRITICAL'],['#AEC9C4','#50FBB7','#FFB86B','#FF7076']),
             'Outcome':(['Validated','Quarantined','Accepted','Rejected'],['#50FBB7','#FFB86B','#50FBB7','#FF7076'])}
    if color:
        domain,colors=domains.get(color,([],COLORS));pairs=[(d,c) for d,c in zip(domain,colors) if d in frame[color].values]
        scale=alt.Scale(domain=[p[0] for p in pairs],range=[p[1] for p in pairs]) if pairs else alt.Scale(range=COLORS)
        c=alt.Color(f'{color}:N',title=None,scale=scale,legend=alt.Legend(orient='bottom'))
    else:c=alt.value(COLORS[0])
    spec=alt.Chart(frame).mark_bar(cornerRadiusEnd=3).encode(x=alt.X(f'{quantity}:Q',title=label),y=alt.Y(f'{category}:N',title=None,sort='-x'),color=c,tooltip=[alt.Tooltip(f'{category}:N',title=display_label(category)),alt.Tooltip(f'{quantity}:Q',title=label,format=',.3~f')]).properties(height=185)
    st.altair_chart(spec,width='stretch',key=key)


chart=pills
