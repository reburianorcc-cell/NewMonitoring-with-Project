"""Affected population and separately validated casualty totals."""
from html import escape
import pandas as pd
import streamlit as st
from ..data import num, records
from ..ui import metrics, table
from ..charts import bars, by_area


def clean_records(d,name):
    display=records(d,name).rename(columns={'SpotName':'Spot Name','ItemName':'Record ID',
        'Update date and time':'Last Updated','changer':'Updated By'}).astype(object)
    return display.where(display.notna(),'Not provided')


@st.dialog('Casualty details',width='large')
def casualty_details(d):
    area_label=st.session_state.get('geo_group_label','City/Municipality')
    st.caption('Regional totals from the historical report, filtered by '+area_label+'. Validated and for-validation counts are shown separately.')
    frame=d['Cassualties version 2']
    if frame.empty:
        st.info('No casualty records for this selection.')
        return
    data=by_area(d,'Cassualties version 2',{'Validated deaths':4,'Validated injured':5,'Validated missing':6,
        'Deaths for validation':7,'Injured for validation':8,'Missing for validation':9})
    data=data.rename(columns={'Municipality':area_label})
    table(data)
    with st.expander('Original source fields',expanded=False):
        table(clean_records(d,'Cassualties version 2'))


def render(d):
    area_label=st.session_state.get('geo_group_label','City/Municipality')
    st.markdown('''<style>
    [class*="st-key-pop_panel_"]{background:#fff!important;border:1px solid #dce5ef!important;border-radius:11px!important;padding:14px!important;box-sizing:border-box}
    .st-key-pop_panel_families .sr-track>span{background:#00a58b!important}
    .pop-takeaway{background:#edf6ff;border-left:3px solid #168bff;border-radius:7px;padding:11px 14px;font-size:13px;line-height:1.6;color:#35516e;margin:8px 0 12px}
    .st-key-pop_details button{color:#0869c5!important;background:#edf6ff!important;border-color:#b5d5f6!important}
    .st-key-pop_panel_casualties .sitrep-table th:not(:first-child){text-align:right}
    @media(min-width:751px){
      [data-testid="stColumn"]:has(.st-key-pop_panel_persons)>[data-testid="stVerticalBlock"],
      [data-testid="stColumn"]:has(.st-key-pop_panel_families)>[data-testid="stVerticalBlock"]{height:100%;display:flex;flex-direction:column}
      .st-key-pop_panel_persons,.st-key-pop_panel_families{height:100%!important;flex:1}
    }
    </style>''',unsafe_allow_html=True)
    metrics([('Affected Persons',num(d,'Affected population',6)),
             ('Affected Families',num(d,'Affected population',5)),
             ('Currently Displaced Persons',num(d,'Affected population',12)+num(d,'Affected population',16)),
             ('Validated Deaths',num(d,'Cassualties version 2',4))],icons=['people','people','people','warning'])
    regional=by_area(d,'Affected population',{'Persons':6}).groupby('Municipality')['Persons'].sum()
    if regional.sum()>0:
        largest=regional.idxmax()
        st.markdown(f'<div class="pop-takeaway"><b>{escape(str(largest))}</b> accounts for <b>{regional.max()/regional.sum():.1%}</b> of affected persons in the current selection.</div>',unsafe_allow_html=True)
    left,right=st.columns(2,gap='medium')
    with left,st.container(border=True,key='pop_panel_persons'):
        bars(by_area(d,'Affected population',{'Persons':6}),'Municipality','Persons','Affected Persons by '+area_label+'',compact=True)
    with right,st.container(border=True,key='pop_panel_families'):
        bars(by_area(d,'Affected population',{'Families':5}),'Municipality','Families','Affected Families by '+area_label+'',compact=True)
    with st.container(border=True,key='pop_panel_casualties'):
        heading,action=st.columns([4,1],vertical_alignment='center')
        with heading:st.subheader('Casualty Summary')
        with action:
            if st.button('View details',key='pop_details',icon=':material/open_in_new:'):
                casualty_details(d)
        if d['Cassualties version 2'].empty:
            st.info('No casualty records for this selection.')
        else:
            table(pd.DataFrame([
                ['Validated',num(d,'Cassualties version 2',4),num(d,'Cassualties version 2',5),num(d,'Cassualties version 2',6)],
                ['For validation',num(d,'Cassualties version 2',7),num(d,'Cassualties version 2',8),num(d,'Cassualties version 2',9)]
                ],columns=['Status','Deaths','Injured','Missing']))
        st.caption('For-validation figures are pending confirmation and are not added to validated totals.')
    st.caption('Historical snapshot · Figures follow the location filters. Age and vulnerable-group breakdowns are not supplied.')
    with st.expander('Source records',expanded=False):
        selected=st.selectbox('Record category',['Affected population','Cassualties version 2'],key='population_source')
        table(clean_records(d,selected))
