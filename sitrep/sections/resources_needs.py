"""Reported service availability; resource quantities are not present in this template."""
import re
import pandas as pd
import streamlit as st
from ..charts import bars
from ..data import records
from ..ui import metrics,table

SERVICES={'Communications':'Communication Lines','Seaports':'Status Seaports','Airports':'Status of Airports','Water':'Water Supply','Power':'Power'}


def reported_status(frame,sheet):
    if sheet in ['Water Supply','Power']:
        remarks=frame.iloc[:,8 if sheet=='Water Supply' else 9].fillna('').astype(str)
        def restoration(text):
            text=text.lower()
            if re.search(r'not\s+(?:yet\s+)?restored|unrestored|ongoing|on.?going',text):return 'Not restored'
            if 'partial' in text:return 'Partial service'
            if 'restored' in text:return 'Restored'
            return 'Not specified'
        return remarks.map(restoration)
    def normalize(value):
        clean=re.sub(r'[^a-z]','',str(value).lower())
        return {'operational':'Operational','nonoperational':'Non-operational','partiallyoperational':'Partial service'}.get(clean,'Not specified')
    return frame.iloc[:,5].map(normalize)


@st.dialog('Service details',width='large')
def service_details(d):
    label=st.selectbox('Service',list(SERVICES),key='resource_detail_service')
    sheet=SERVICES[label];frame=d[sheet]
    if frame.empty:
        st.info('No service records for this selection.');return
    status=reported_status(frame,sheet)
    choices=['All statuses']+sorted(status.unique())
    choice=st.selectbox('Reported status',choices,key='resource_detail_status')
    display=records(d,sheet).copy()
    display.insert(0,'Display status',status.values)
    if choice!='All statuses':display=display.loc[display['Display status'].eq(choice)]
    display=display.rename(columns={'SpotName':'Spot Name','ItemName':'Record ID','Update date and time':'Last Updated','changer':'Updated By'}).astype(object)
    st.caption(f'{len(display):,} records · Current Region filter applied. Water and power status is based on explicit restoration remarks; missing status stays unspecified.')
    table(display.where(display.notna(),'Not provided'))


def service_chart(d,label):
    sheet=SERVICES[label];frame=d[sheet];status=reported_status(frame,sheet)
    counts=status.value_counts()
    bars(pd.DataFrame({'Status':counts.index,'Records':counts.values}),'Status','Records',label+' Status',compact=True)
    total=len(frame)
    if total:
        good=int(status.isin(['Operational','Restored']).sum())
        unit='provider records' if label=='Communications' else 'reported records'
        st.caption(f'{good:,} of {total:,} {unit} {"restored" if label in ["Water","Power"] else "operational"} ({good/total:.1%}).')
    if label in ['Water','Power']:st.caption('Restoration status uses explicit remarks. Unspecified does not mean an ongoing outage.')


def render(d):
    area_label=st.session_state.get('geo_group_label','City/Municipality')
    st.markdown('''<style>
    [class*="st-key-service_panel_"]{background:#fff!important;border:1px solid #dce5ef!important;border-radius:11px!important;padding:14px!important;box-sizing:border-box}
    .service-note{background:#edf6ff;border-left:3px solid #168bff;border-radius:7px;padding:11px 14px;font-size:13px;color:#35516e;line-height:1.6;margin:8px 0 12px}
    @media(min-width:751px){
      [data-testid="stColumn"]:has([class*="st-key-service_panel_"])>[data-testid="stVerticalBlock"]{height:100%;display:flex;flex-direction:column}
      [class*="st-key-service_panel_"]{height:100%!important;flex:1}
    }
    </style>''',unsafe_allow_html=True)
    def operational(sheet):return int(reported_status(d[sheet],sheet).eq('Operational').sum())
    metrics([('Operational Communication Records',operational('Communication Lines')),
             ('Operational Seaport Records',operational('Status Seaports')),
             ('Operational Airport Records',operational('Status of Airports')),
             ('Resource Quantities','Not provided')],icons=['box','road','road','box'])
    st.markdown('<div class="service-note">Resource stock, required quantities, and shortages are not included in this workbook. Missing quantities are not zero.</div>',unsafe_allow_html=True)
    heading,action=st.columns([4,1],vertical_alignment='center')
    with heading:st.subheader('Service Availability')
    with action:
        if st.button('View service details',key='resource_service_details',icon=':material/open_in_new:'):
            service_details(d)
    left,right=st.columns(2,gap='medium')
    with left,st.container(border=True,key='service_panel_communications'):
        service_chart(d,'Communications')
        st.caption('Provider records may repeat across locations; these are not unique municipality counts.')
    with right,st.container(border=True,key='service_panel_transport'):
        service_chart(d,'Seaports')
        service_chart(d,'Airports')
    left,right=st.columns(2,gap='medium')
    with left,st.container(border=True,key='service_panel_water'):service_chart(d,'Water')
    with right,st.container(border=True,key='service_panel_power'):service_chart(d,'Power')
    st.caption('Historical report · Counts and percentages follow the location filters and describe supplied records, not nationwide service coverage.')
    with st.expander('Source records',expanded=False):
        label=st.selectbox('Service',list(SERVICES),key='resource_source_service')
        display=records(d,SERVICES[label]).astype(object)
        table(display.where(display.notna(),'Not provided'))
