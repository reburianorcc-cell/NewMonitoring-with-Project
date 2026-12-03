"""Geographic impact comparisons from the selected historical workbook."""
from html import escape
import pandas as pd
import streamlit as st
from ..data import num, records
from ..ui import metrics, table
from ..charts import bars, by_area


def locations(frame):
    """Keep names qualified by province so separate municipalities do not merge."""
    result=frame.copy()
    result['Area']=result.apply(lambda row:' · '.join(str(row[c]).strip() for c in ['Municipality','Province'] if c in row.index and pd.notna(row[c]) and str(row[c]).strip()) or 'Location not specified',axis=1)
    return result


@st.dialog('Area details',width='large')
def area_details(frame):
    st.caption('Incident records follow the selected location filters. Counts indicate reports, not severity.')
    if frame.empty:
        st.info('No incident records for this selection.')
        return
    data=locations(frame)
    choices=sorted(data['Area'].unique())
    selected=st.selectbox('Municipality / province',choices,key='affected_area_details_choice')
    selected_rows=data.loc[data.Area.eq(selected)]
    st.markdown(f'**{len(selected_rows):,} reported incident records**')
    for _,row in selected_rows.iterrows():
        kind=str(row.iloc[4]) if pd.notna(row.iloc[4]) else 'Incident type not provided'
        barangay=str(row.get('Barangay','')) if pd.notna(row.get('Barangay')) else 'Barangay not provided'
        with st.expander(f'{kind} · {barangay} · {row.iloc[0]}'):
            for label,value in [('Region',row.get('Region')),('Occurrence date',row.iloc[5]),('Description',row.iloc[7]),('Actions taken',row.iloc[8]),('Remarks',row.iloc[9]),('Reported flood status',row.iloc[10])]:
                if pd.notna(value):
                    st.markdown(f'**{label}**')
                    st.text(str(value))


def render(d):
    area_label=st.session_state.get('geo_group_label','City/Municipality')
    st.markdown('''<style>
    [class*="st-key-area_panel_"]{background:#fff!important;border:1px solid #dce5ef!important;border-radius:11px!important;padding:14px!important;box-sizing:border-box}
    .area-flood-note{background:#fff;border:1px solid #d8e9e4;border-left:4px solid #00ad85;border-radius:9px;padding:12px 15px;font-size:13px;color:#35516e;margin:2px 0 12px;line-height:1.6}
    .st-key-open_area_details button{color:#0869c5!important;background:#edf6ff!important;border-color:#b5d5f6!important}
    [class*="st-key-area_panel_"]{min-height:0!important;height:auto!important}
    [class*="st-key-area_panel_"] .sr-chart{padding-bottom:6px;margin-bottom:0}
    </style>''',unsafe_allow_html=True)
    incidents=d['Related Incidents']
    floods=incidents.loc[incidents.iloc[:,4].fillna('').astype(str).str.contains('flood',case=False)].copy()
    metrics([('Affected Barangays',num(d,'Affected population',4)),
             ('Areas with Affected Population',d['Affected population']['_municipality'].nunique()),
             ('Related Incidents',len(incidents))],icons=['map','pin','warning'])
    if floods.empty:
        summary='No flood incident records for this selection.'
    else:
        statuses=floods.iloc[:,10].fillna('Not specified').astype(str).str.strip().replace('','Not specified').value_counts()
        if len(statuses)==1 and str(statuses.index[0]).casefold()=='subsided':
            summary=f'<b>{len(floods):,} flood incident records — all reported as subsided.</b>'
        else:
            summary=f'<b>{len(floods):,} flood incident records</b> · '+ ' · '.join(f'{escape(str(status))}: {count:,}' for status,count in statuses.items())
    st.markdown(f'<div class="area-flood-note">{summary}<br>Reported status at the historical snapshot date.</div>',unsafe_allow_html=True)
    left,right=st.columns(2,gap='medium')
    with left,st.container(border=True,key='area_panel_barangays'):
        bars(by_area(d,'Affected population',{'Barangays':4}),'Municipality','Barangays','Affected Barangays by '+area_label+'',compact=True)
    with right,st.container(border=True,key='area_panel_persons'):
        bars(by_area(d,'Affected population',{'Persons':6}),'Municipality','Persons','Affected Persons by '+area_label+'',compact=True)
    left,right=st.columns(2,gap='medium')
    with left,st.container(border=True,key='area_panel_flood'):
        flood_counts=pd.DataFrame({'Region':floods['_municipality'],'Status':floods.iloc[:,10].fillna('Not specified').astype(str).str.strip().replace('','Not specified'),'Records':1})
        bars(flood_counts,'Region','Records','Flood Incident Records by '+area_label+'',series='Status',compact=True,hide_zero=True)
        st.caption('Counts represent flood incident records, not the number of affected barangays.')
    with right,st.container(border=True,key='area_panel_locations'):
        heading,action=st.columns([1.4,1],vertical_alignment='center')
        with heading:
            st.subheader('Most Reported Incident Locations')
        with action:
            if st.button('View area details',key='open_area_details',icon=':material/open_in_new:'):
                area_details(incidents)
        qualified=locations(incidents)
        counts=qualified['Area'].value_counts().head(5)
        bars(pd.DataFrame({'Area':counts.index,'Records':counts.values}),'Area','Records','',compact=True,dense=True)
        st.caption('Top 5 municipality / province locations by report count, not severity. View area details for all locations.')
    st.caption('Selected report · All charts follow the location filters. A map requires supplied coordinates or boundary polygons.')
    with st.expander('Source records',expanded=False):
        selected=st.selectbox('Record category',['Affected population','Related Incidents'],key='affected_area_source')
        display=records(d,selected).astype(object)
        table(display.where(display.notna(),'Not provided'))
