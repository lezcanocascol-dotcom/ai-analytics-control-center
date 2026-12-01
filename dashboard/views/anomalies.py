import json
from pathlib import Path
import pandas as pd
import streamlit as st
from dashboard.services import data,review
from dashboard.components.ui import choose,ranges,chart,table,export


def render(root,run):
    st.header('Anomaly Detection Center')
    st.warning('Detector V3 is experimental and requires human supervision. Unmatched outputs are protocol proxies, not confirmed false positives.')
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
    for key in ('source','kpi_id','severity','current_status','channel','campaign','country','device'):
        value=choose(key.replace('_',' ').title(),rows[key],f'ep-{key}');rows=data.exact_slice(rows,{key:value})
    dates=rows[['first_detected_at','last_detected_at']].melt(value_name='date');lo,hi=ranges(dates,'date','ep-date')
    if lo and hi:rows=rows.loc[rows.first_detected_at.le(str(hi))&rows.last_detected_at.ge(str(lo))]
    table(rows[['incident_id','source','kpi_id','segment','severity','current_status','first_detected_at','last_detected_at']]);export(rows,'episodes','episodes-'+run['run_id'])
    if rows.empty:return
    eid=st.selectbox('Investigate incident',rows.incident_id.tolist()); ep=rows.loc[rows.incident_id.eq(eid)].iloc[0].to_dict();ref=obj(ep['evidence_reference']);st.json({k:ep[k] for k in ('source','kpi_id','segment','severity','first_detected_at','last_detected_at','current_status','reviewer_decision','reviewer_notes')})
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
