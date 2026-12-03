"""Single-event status and reported disruptions from the selected workbook."""
from html import escape
import pandas as pd
import streamlit as st
from ..ui import metrics, icon, table
from ..charts import bars
from ..data import records


@st.dialog('Incident counts and shares', width='large')
def incident_details(incidents):
    total=len(incidents)
    st.caption('Based on the current Region filter and the selected SitRep tables.')
    if not total:
        st.info('No incident records for this selection.')
        return
    counts=incidents.iloc[:,4].fillna('Not specified').value_counts()
    st.markdown(f'**{total:,} incident records · {len(counts):,} incident types**')
    table(pd.DataFrame({'Incident type':counts.index,'Records':counts.values,
                        'Share of all records':[f'{n/total:.1%}' for n in counts.values]}))
    st.caption('Percentages use all incident records in the selected region. Rounded shares may not add up to exactly 100%.')
    selected=st.selectbox('View incident information',list(counts.index),key='calamity_incident_detail_type')
    details=incidents.loc[incidents.iloc[:,4].fillna('Not specified').eq(selected)]
    st.markdown(f'**{escape(str(selected))} — {len(details):,} records**')
    for _,record in details.iterrows():
        location=' · '.join(str(record[c]) for c in ['Region','Province','Municipality','Barangay'] if c in record.index and pd.notna(record[c]))
        with st.expander(location or str(record.iloc[0])):
            for title,index in [('Date of occurrence',5),('Time of occurrence',6),('Description',7),('Actions taken',8),('Remarks',9),('Flood status',10)]:
                value=record.iloc[index]
                if pd.notna(value):
                    st.markdown(f'**{title}**')
                    st.text(str(value))


def render(d):
    area_label=st.session_state.get('geo_group_label','City/Municipality')
    st.markdown('''<style>
    .st-key-calamity_types,.st-key-calamity_regions,.st-key-calamity_timeline,.st-key-calamity_suspensions{background:#fff!important;border:1px solid #dce5ef!important;border-radius:11px!important;padding:14px!important;box-shadow:0 2px 8px #24446b06}
    /* Stretch each pair to the same row height; allow content to grow. */
    @media(min-width:751px){
      [data-testid="stColumn"]:has(.st-key-calamity_types)>[data-testid="stVerticalBlock"],
      [data-testid="stColumn"]:has(.st-key-calamity_regions)>[data-testid="stVerticalBlock"],
      [data-testid="stColumn"]:has(.st-key-calamity_timeline)>[data-testid="stVerticalBlock"],
      [data-testid="stColumn"]:has(.st-key-calamity_suspensions)>[data-testid="stVerticalBlock"]{height:100%;display:flex;flex-direction:column}
      .st-key-calamity_types,.st-key-calamity_regions{min-height:240px!important;height:100%!important;flex:1;box-sizing:border-box}
      .st-key-calamity_timeline,.st-key-calamity_suspensions{min-height:310px!important;height:100%!important;flex:1;box-sizing:border-box}
    }
    .st-key-open_incident_details button{color:#0869c5!important;background:#edf6ff!important;border-color:#b5d5f6!important;font-weight:600!important}
    .st-key-open_incident_details button:hover{background:#dfeeff!important;border-color:#168bff!important}
    .st-key-open_incident_details button p{color:#0869c5!important}
    .status-card-gap{height:10px}
    .event-banner{display:flex;align-items:center;gap:16px;background:linear-gradient(110deg,#eaf4ff,#fff 75%);border:1px solid #d8e6f5;border-radius:12px;padding:18px 20px;border-left:4px solid #168bff}
    .event-icon{width:48px;height:48px;flex-shrink:0;display:flex;align-items:center;justify-content:center;background:#dcecff;color:#1377d2;border-radius:12px}.event-icon svg{width:28px;height:30px}
    .event-name{font-size:23px;font-weight:800;color:#102e54;line-height:1.25}.event-sub{font-size:13px;color:#58728e;margin-top:5px}
    .event-meta{margin-left:auto;text-align:right;font-size:13px;color:#58728e;line-height:1.8}.event-meta b{color:#254262}
    .status-note{padding:11px 14px;background:#f4f8fd;border-radius:8px;color:#526c88;font-size:13px;line-height:1.6;margin:6px 0 2px}
    @media(max-width:750px){.event-banner{flex-wrap:wrap}.event-meta{margin-left:64px;text-align:left}.event-name{font-size:20px}}
    </style>''', unsafe_allow_html=True)
    main=d['Main Spot']
    if main.empty:
        st.info('No main event has been uploaded.')
        return
    row=main.iloc[0]
    def safe(value, fallback='Not provided'):
        return escape(str(value)) if pd.notna(value) else fallback
    updated=pd.to_datetime(row.iloc[5],errors='coerce')
    timestamp=updated.strftime('%d %b %Y · %I:%M %p') if pd.notna(updated) else 'Not provided'
    st.markdown(f'''<div class="event-banner"><div class="event-icon">{icon('warning')}</div>
    <div><div class="event-name">{safe(row.iloc[0])}</div><div class="event-sub">{safe(row.iloc[2])} · {safe(row.iloc[1])}</div></div>
    <div class="event-meta"><b>Situation Report {safe(row.iloc[3])}</b><br>{timestamp}<br>Alert status: {safe(row.iloc[4], 'Not stated in source')}</div></div>''',unsafe_allow_html=True)
    incidents=d['Related Incidents']
    types=incidents.iloc[:,4].dropna().value_counts()
    if not types.empty:
        st.markdown(f'<div class="status-note"><b>Situation summary</b><br>{escape('Flooding' if str(types.index[0])=='Flooded Areas' else str(types.index[0]))} accounts for <b>{types.iloc[0]/len(incidents):.1%}</b> of the <b>{len(incidents):,}</b> reported incidents. Records cover {incidents["_region"].nunique():,} reporting regions.</div>',unsafe_allow_html=True)
    metrics([('Class Suspension Records',len(d['Class Suspension'])),
             ('Work Suspension Records',len(d['Work Suspension'])),
             ('Related Incidents',len(incidents))],icons=['school','briefcase','warning'])
    st.markdown('<div class="status-card-gap"></div>',unsafe_allow_html=True)
    left,right=st.columns([1.25,1],gap='medium')
    with left:
        with st.container(border=True,key='calamity_types'):
            types=incidents.iloc[:,4].dropna().value_counts()
            bars(pd.DataFrame({'Type':[('Strong winds / Tornado' if str(t)=='Tornado/Destructive Winds/Strong Winds' else t) for t in types.index],'Reports':types.values}),
                 'Type','Reports','Reported Incident Types',compact=True)
            if not types.empty:
                if st.button('View incident details',key='open_incident_details',icon=':material/open_in_new:'):
                    incident_details(incidents)
    with right:
        with st.container(border=True,key='calamity_regions'):
            regions=incidents['_region'].value_counts()
            bars(pd.DataFrame({'Region':regions.index,'Reports':regions.values}),
                 'Region','Reports','Incident Records by '+area_label+'',compact=True)
    left,right=st.columns([1.25,1],gap='medium')
    with left:
        with st.container(border=True,key='calamity_timeline'):
            st.subheader('Daily Incident Records')
            dates=pd.to_datetime(incidents.iloc[:,5],errors='coerce').dt.normalize()
            daily=dates.dropna().value_counts().sort_index()
            if daily.empty:
                st.info('No incident occurrence dates for this selection.')
            else:
                daily=daily.reindex(pd.date_range(daily.index.min(),daily.index.max(),freq='D'),fill_value=0)
                trend=pd.DataFrame({'Date':daily.index,'Records':daily.values})
                encoding={
                    'x':{'field':'Date','type':'temporal','title':None,
                         'axis':{'format':'%d %b','values':[v.isoformat() for v in daily.index],
                                 'labelAngle':0,'grid':False,'labelOverlap':True}},
                    'y':{'field':'Records','type':'quantitative','title':'Incident records',
                         'axis':{'tickMinStep':1,'grid':False},'scale':{'zero':True,'domainMax':max(1,int(daily.max()*1.2))}},
                    'tooltip':[{'field':'Date','type':'temporal','format':'%d %b %Y'},
                               {'field':'Records','type':'quantitative','format':',.0f'}]}
                st.vega_lite_chart(trend,{
                    'height':190,
                    'encoding':encoding,
                    'layer':[
                        {'mark':{'type':'line','point':{'filled':True,'size':45},'color':'#007eaf','strokeWidth':2.5}},
                        {'mark':{'type':'text','dy':-13,'fontSize':13,'fontWeight':600,'color':'#254262'},
                         'encoding':{'text':{'field':'Records','type':'quantitative','format':',.0f'}}}],
                    'config':{'background':'transparent','view':{'stroke':None},
                              'axis':{'labelColor':'#657d98','titleColor':'#657d98','labelFontSize':13}}},width='stretch')
                peak=daily.idxmax()
                st.caption(f'Peak: {daily.max():,} incidents on {peak:%d %b %Y}.',help=f'Grouped by occurrence date, not upload date. Records without a valid occurrence date: {dates.isna().sum():,}.')
    with right:
        with st.container(border=True,key='calamity_suspensions'):
            groups=[]
            for sheet,kind in [('Class Suspension','Class suspension'),('Work Suspension','Work suspension')]:
                counts=d[sheet]['_region'].value_counts()
                groups.append(pd.DataFrame({'Region':counts.index,'Records':counts.values,'Record type':kind}))
            suspensions=pd.concat(groups,ignore_index=True)
            bars(suspensions,'Region','Records','Suspension Records by '+area_label+'',series='Record type',compact=True,dense=True,hide_zero=True)
            st.caption('Zero-value bars are omitted. Counts represent reported records, not active suspensions.')
    st.caption('Historical snapshot · Record counts follow the location filters. Suspension entries may cover multiple municipalities.')
    with st.expander('Source records',expanded=False):
        selected=st.selectbox('Record category',['Main Spot','Class Suspension','Work Suspension','Related Incidents'],key='calamity_source_category')
        display=records(d,selected).copy()
        headings={'SpotName':'Spot Name','ItemName':'Record ID','Event:':'Event',
                  'Sitrep No.':'Report No.','NDRRMOC Alert Status':'Alert Status',
                  'Update date and time':'Last Updated','changer':'Updated By'}
        display=display.rename(columns=headings)
        for column in display.columns:
            if column=='Last Updated':
                display[column]=display[column].map(lambda value: pd.to_datetime(value).strftime('%d %b %Y, %I:%M %p') if pd.notna(value) else 'Not provided')
        display=display.astype(object).where(display.notna(),'Not provided')
        table(display)
