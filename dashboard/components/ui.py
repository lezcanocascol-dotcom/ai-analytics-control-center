"""Shared selectors, charting, safe display and scoped exports."""
import io
from datetime import date
import pandas as pd
import altair as alt
import streamlit as st


def choose(label,seq,key):
    seq=sorted({str(x) for x in seq if pd.notna(x) and str(x)!=''})
    return st.selectbox(label,[None,*seq],format_func=lambda x:x if x is not None else 'All',key=key) if seq else None


def ranges(frame,field,key):
    if frame.empty or frame[field].dropna().empty:return None,None
    lo=date.fromisoformat(str(frame[field].dropna().min()));hi=date.fromisoformat(str(frame[field].dropna().max()))
    x=st.date_input('Date range',(lo,hi),min_value=lo,max_value=hi,key=key)
    return tuple(x) if len(x)==2 else (x[0],x[0]) if x else (lo,hi)


def chart(frame,x,y,*,color=None,key=None):
    if frame.empty or not any(frame[c].notna().any() for c in y):st.info('No authorized numeric values for this selection.');return
    # Keep explicit gaps in lines rather than connecting across unavailable dates.
    d=frame[[x,*y]+([color] if color and color not in y else [])].copy()
    if color is None:
        d=d.melt(id_vars=[x],value_vars=y,var_name='series',value_name='plot_value'); color='series';y=['plot_value']
    temporal=('date' in x or x=='period_end'); xtype='T' if temporal else 'Q' if pd.api.types.is_numeric_dtype(d[x]) else 'N'
    spec=alt.Chart(d).mark_line(point=True,invalid='break-paths-show-domains').encode(x=alt.X(x,type={'T':'temporal','Q':'quantitative','N':'nominal'}[xtype]),y=alt.Y(f'{y[0]}:Q',scale=alt.Scale(zero=False)),
        color=alt.Color(f'{color}:N',scale=alt.Scale(range=['#50FBB7','#FFB86B','#B6A6F4','#FF7076'])),tooltip=[x,color,y[0]]).interactive()
    st.altair_chart(spec,width='stretch',key=key)


def export_bytes(frame):
    out=frame.copy();safe=lambda v:"'"+v if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r','\n')) else v
    for c in out.columns:
        if not pd.api.types.is_numeric_dtype(out[c]):out[c]=out[c].map(safe)
    buf=io.BytesIO();out.to_excel(buf,index=False,engine='openpyxl')
    return out.to_csv(index=False).encode(),buf.getvalue()


def export(frame,label,key):
    if frame.empty:return
    csv_data,excel_data=export_bytes(frame)
    st.download_button('Download '+label+' CSV',csv_data,f'{key}.csv',mime='text/csv',key='download-'+key+'-csv')
    st.download_button('Download '+label+' Excel',excel_data,f'{key}.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',key='download-'+key+'-xlsx')


def table(frame,limit=250):
    if frame.empty:st.info('No records match the selection.');return
    st.caption(f'{len(frame):,} records match. Showing up to {limit:,}; exports use the full filtered set.')
    visible=frame.head(limit).copy()
    for c in visible.select_dtypes(include=['object'],exclude=['str']).columns:
        visible[c]=visible[c].map(lambda v: None if v is None or (isinstance(v,float) and pd.isna(v)) else str(v))
    st.dataframe(visible,hide_index=True,width='stretch')


def fmt(value,unit=None):
    if value is None or pd.isna(value):return 'N/A'
    return f'{value:,.0f}' if unit=='count' else f'{value:,.2f} {unit}' if unit and unit!='ratio' else f'{value:,.4f}'
