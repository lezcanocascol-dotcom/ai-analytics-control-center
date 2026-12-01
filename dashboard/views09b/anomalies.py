import json
from pathlib import Path
import pandas as pd
import streamlit as st
from dashboard.services import data,review
from dashboard.components09b.design import choose,ranges,chart,table,export,bars


def render(root,run):
    st.header('Anomaly Detection Center')
    st.warning('Detector V3 is experimental and requires human supervision. Unmatched outputs are protocol proxies, not confirmed false positives.')
    original=data.resolve(root,data.REG)
    archived=data.episode_rows(root,run,original)
    sandbox=review.review_path(root)
    reviewed=data.episode_rows(root,run,sandbox) if sandbox.is_file() else archived
    source_rows=data.runfile(root,run,'detector/signals.csv','csv',('date',)); priority=data.runfile(root,run,'priority_register.json')
    signals_path=data.resolve(root,Path(run['path'])/'detector/signals.csv')
    critical=None if priority is None else sum(r['severity']=='CRITICAL' for r in priority)
    vals=[('Statistical signals',len(source_rows) if signals_path.is_file() else None),('Prioritized incidents',len(priority) if priority is not None else None),('Critical episodes in queue',critical),
          ('Human-confirmed',sum(r['reviewer_decision']=='CONFIRMED_BY_REVIEWER' for r in reviewed) if reviewed else None),('Open investigations',sum(r['current_status'] in ('OPEN','UNDER_REVIEW','REOPENED') for r in reviewed) if reviewed else None)]
    for c,(label,value) in zip(st.columns(5),vals):c.metric(label,'N/A' if value is None else f'{value:,}',border=True)
    st.caption('Signals are counted across this run’s history. Priority counts use the report period. Human counts use the sandbox where available, otherwise the historical registry; confirmation is a human decision.')
    active=st.radio('View',['Investigation','Signal registers','Detector comparison'],horizontal=True)
    if active=='Detector comparison':
        st.caption('Separate controlled holdout comparison; never combined with simulated production.')
        f=data.read(root,'data/processed/hybrid/holdout/metrics.csv','csv');unit=st.selectbox('Evaluation unit',['incident','alert','actionable']);table(f.loc[f.unit.eq(unit),['detector','precision','recall','f1','coverage','true_positives','evaluable','volume','daily_volume']]);export(f.loc[f.unit.eq(unit)],'holdout comparison','comparison');return
    if active=='Signal registers':
        artifact=st.selectbox('Register',['signals','candidates','incidents','actionable','critical']);name=f'detector/{artifact}.csv';f=data.runfile(root,run,name,'csv')
        if artifact=='critical' and f.empty:
            f=data.runfile(root,run,'detector/incidents.csv','csv');f=f.loc[f.severity.eq('CRITICAL')] if 'severity' in f else f
        if not f.empty:
            for k in ('source','kpi_id','severity'):
                if k in f:f=data.exact_slice(f,{k:choose(k,f[k],f'sig-{k}')})
            lo,hi=ranges(f,'date','sig-range')
            if lo and hi:f=f.loc[f.date.between(str(lo),str(hi))]
        table(f);export(f,'register','register-'+run['run_id']);return
    target=review.review_path(root); mode=st.radio('Registry mode',['Read-only demo','Local review sandbox'],horizontal=True)
    writable=mode=='Local review sandbox'
    if writable and not target.exists():
        st.caption('Create a separate SQLite copy. Historical evidence is never changed.')
        ok=st.checkbox('I confirm creating an independent review database')
        if st.button('Create sandbox',disabled=not ok):review.create_copy(root,ok);st.rerun()
        return
    registry=target if writable else data.resolve(root,data.REG)
    rows=pd.DataFrame(data.episode_rows(root,run,registry));
    if rows.empty:st.info('No persistent episodes ingested for this run. Inspect the run signal registers.');return
    def obj(value):return json.loads(value)
    for key in ('channel','campaign','country','device'):
        rows[key]=rows.segment.map(lambda s:obj(s).get(key))
    # Do not drag a missing segment dimension into a broader source total.
    with st.expander('Advanced incident filters'):
        fields=('source','kpi_id','severity','current_status','channel','campaign','country','device')
        for start in (0,4):
            for col,key in zip(st.columns(4),fields[start:start+4]):
                with col:value=choose(key.replace('_',' ').title(),rows[key],f'ep-{key}')
                rows=data.exact_slice(rows,{key:value})
        dates=rows[['first_detected_at','last_detected_at']].melt(value_name='date');lo,hi=ranges(dates,'date','ep-date')
        if lo and hi:rows=rows.loc[rows.first_detected_at.le(str(hi))&rows.last_detected_at.ge(str(lo))]
    for col,field in zip(st.columns(3),('severity','source','kpi_id')):
        with col:
            st.subheader('By '+field.replace('_id','').replace('_',' '));counts=rows[field].value_counts().rename('Episodes').reset_index()
            bars(counts,field,'Episodes',label='Episodes',key='anomaly-'+field,color=field if field=='severity' else None)
    with st.expander('Incident table and filtered export',expanded=True):
        table(rows[['incident_id','source','kpi_id','segment','severity','current_status','first_detected_at','last_detected_at']],25);export(rows,'episodes','episodes-'+run['run_id'])
    if rows.empty:return
    st.subheader('Investigate an episode')
    eid=st.selectbox('Investigate incident',rows.incident_id.tolist()); ep=rows.loc[rows.incident_id.eq(eid)].iloc[0].to_dict();ref=obj(ep['evidence_reference']);st.caption(f"{ep['source']} · {ep['kpi_id']} · {ep['severity']} · {ep['current_status']} · {ep['first_detected_at']} to {ep['last_detected_at']}")
    with st.expander('Segment and reviewer decision'):st.json({k:ep[k] for k in ('segment','reviewer_decision','reviewer_notes')})
    cand=data.runfile(root,run,'detector/candidates.csv','csv'); matches=cand.loc[cand.incident_id.eq(ref['key'])].copy() if 'incident_id' in cand else pd.DataFrame()
    if not matches.empty:
        s=matches.sort_values('date').iloc[-1]; hist=data.runfile(root,run,'detector/availability.csv','csv',('date','source','kpi_id','segment','observed','expected','state'))
        hist=data.exact_slice(hist,{'source':s.source,'kpi_id':s.kpi_id,'segment':s.segment}); hist=hist.loc[hist.date.le(run['analysis_date'])]
        st.subheader('Observed and expected · exact stream');chart(hist,'date',['observed','expected']);
        cols=[k for k in ('date','observed','expected','relative_change','statistical_score','method','historical_n','impact_proxy','impact_unit','persistence_days','reason') if k in matches]
        table(matches[cols]);st.caption('Check coverage and compare the affected slice with its recorded historical reference. Impact is a proxy, not realized loss.')
    with st.expander('Audit history'):
        table(pd.DataFrame(data.episode_history(registry,ep['scenario'],eid)))
        if writable:table(pd.DataFrame(review.events(root,ep['scenario'],eid)))
    if writable:
        with st.form('human-review'):
            action=st.selectbox('Review action',['Mark as under review','Confirm incident','Dismiss incident','Resolve incident','Reopen incident','Add reviewer notes'])
            reviewer=st.text_input('Reviewer'); notes=st.text_area('Notes');ok=st.checkbox('I confirm this change to the sandbox only');save=st.form_submit_button('Save review')
        if save:
            try:review.apply(root,ep['scenario'],eid,action,reviewer,notes,ok,readonly=False);st.success('Sandbox review saved.');st.rerun()
            except (ValueError,PermissionError) as e:st.error(str(e))
