from html import escape
import streamlit as st
import pandas as pd
from ..data import num
from ..ui import icon,table
from ..charts import bars,source,by_area

def render(d):
 area_label=st.session_state.get('geo_group_label','Region')
 st.markdown('''<style>
[class*="st-key-overview_panel_"]{background:#fff!important;background-image:none!important}[class*="st-key-overview_panel_"]>div{background-color:#fff!important}.overview-figure,.overview-summary{background:#fff!important;background-image:none!important}
[data-testid="stVerticalBlockBorderWrapper"]:has(.sr-compact)>div{padding:11px 13px!important;padding-bottom:12px!important}.overview-figures{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-bottom:10px}.overview-figure{background:linear-gradient(110deg,#fff,var(--pale));border:1px solid var(--line);border-radius:10px;padding:11px 10px;min-height:90px}.overview-figure-top{display:flex;align-items:center;gap:9px}.overview-symbol{display:flex;align-items:center;justify-content:center;width:34px;height:34px;background:var(--color);color:white;border-radius:7px;flex-shrink:0}.overview-symbol svg{width:23px;height:23px}.overview-label{font-size:12px;font-weight:700;color:#183457;line-height:1.45}.overview-number{font-size:27px;font-weight:800;color:#09234b;line-height:1.2;margin:7px 0 2px}.overview-note{font-size:9px;color:#73869f}.overview-summary{background:linear-gradient(110deg,#edf6ff,#fff);border:1px solid #d6e6f6;border-left:4px solid #168bff;border-radius:9px;padding:13px 15px;font-size:13px;line-height:1.7;color:#4e6d8c;margin-bottom:12px}.overview-summary strong{display:block;color:#123858;font-size:12px;margin-bottom:4px}.overview-heading{font-weight:800;font-size:14px;color:#123858;margin:2px 0 12px}
</style>''',unsafe_allow_html=True)
 left,center,right=st.columns([.85,1.55,1.1],gap='small')
 with left:
  st.markdown('<div class="overview-heading">Key Figures</div>',unsafe_allow_html=True)
  figures=[('Affected Persons',num(d,'Affected population',6),'people','#168bff','#eef6ff','#d4e6fb'),('Affected Families',num(d,'Affected population',5),'home','#00ad85','#eefbf7','#d3eee7'),('Currently Displaced',num(d,'Affected population',12)+num(d,'Affected population',16),'people','#8054ed','#f5f0ff','#e4dafa'),('Current ECs',num(d,'Affected population',8),'home','#ff9b16','#fff7ed','#f6e5cd'),('Affected Barangays',num(d,'Affected population',4),'map','#03a7bd','#ecfaff','#d3edf4'),('Validated Deaths',num(d,'Cassualties version 2',4),'people','#f05a71','#fff1f3','#f7dce2')]
  cards=[]
  for label,value,kind,color,pale,line in figures:
   cards.append(f'<div class="overview-figure" style="--color:{color};--pale:{pale};--line:{line}"><div class="overview-figure-top"><span class="overview-symbol">{icon(kind)}</span><span class="overview-label">{escape(label)}</span></div><div class="overview-number">{value:,.0f}</div></div>')
  st.markdown('<div class="overview-figures">'+''.join(cards)+'</div>',unsafe_allow_html=True)
  with st.container(border=True,key='overview_panel_0'):bars(by_area(d,'Affected population',{'Barangays':4}),'Municipality','Barangays','Affected Barangays')
 with center:
  affected=num(d,'Affected population',6);families=num(d,'Affected population',5)
  inside=num(d,'Affected population',12);outside=num(d,'Affected population',16)
  summary=f'{affected:,.0f} persons from {families:,.0f} families were affected. Currently, {inside:,.0f} persons are inside evacuation centers and {outside:,.0f} outside. Validated casualties: {num(d,"Cassualties version 2",4):,.0f} dead, {num(d,"Cassualties version 2",5):,.0f} injured and {num(d,"Cassualties version 2",6):,.0f} missing.'
  st.markdown('<div class="overview-summary"><strong>Situation Summary</strong>'+escape(summary)+'</div>',unsafe_allow_html=True)
  with st.container(border=True,key='overview_panel_1'):bars(by_area(d,'Affected population',{'Persons':6}),'Municipality','Persons','Affected Persons by '+area_label)
  with st.container(border=True,key='overview_panel_2'):
   st.markdown(f'<div class="overview-heading">Current Displacement</div><div style="font-size:13px;color:#355777;margin-bottom:10px"><b style="color:#168bff">Inside ECs: {inside:,.0f}</b> &nbsp; <b style="color:#c77512">Outside ECs: {outside:,.0f}</b></div>',unsafe_allow_html=True)
   areas=by_area(d,'Affected population',{'Inside ECs':12,'Outside ECs':16})
   grouped=areas.groupby('Municipality',sort=False)[['Inside ECs','Outside ECs']].sum()
   active=grouped.loc[grouped.sum(axis=1)>0].reset_index()
   bars(active.melt('Municipality',var_name='Location',value_name='Persons'),'Municipality','Persons','',series='Location',compact=True)
   zero_count=int((grouped.sum(axis=1)==0).sum())
   if zero_count:st.caption(f'{zero_count} other reporting area(s) reported no current displacement.')
 with right:
  with st.container(border=True,key='overview_panel_3'):
   f=d['Damage to Infrastructure'];amount=num(d,'Damage to Infrastructure',11)
   st.subheader('Estimated Infrastructure Damage')
   if f.empty:st.info('No infrastructure damage records for this selection.')
   elif f['_municipality'].nunique()==1:
    st.markdown(f'<div style="font-size:30px;font-weight:800;color:#123858;margin:6px 0">₱{amount/1000000:,.2f} million</div>',unsafe_allow_html=True)
    st.write(f'{num(d,"Damage to Infrastructure",7):,.0f} damaged assets · '+str(f['_municipality'].iloc[0]))
    st.caption(f'Exact estimate: ₱{amount:,.2f}')
   else:bars(by_area(d,'Damage to Infrastructure',{'PHP':11}),'Municipality','PHP','Damage by '+area_label+' (PHP)')
  with st.container(border=True,key='overview_panel_4'):
   st.subheader('Housing Damage')
   totally=num(d,'Damage Houses ',4);partially=num(d,'Damage Houses ',5)
   st.markdown(f'<div style="font-size:22px;font-weight:800;color:#123858">{totally+partially:,.0f} damaged houses</div>',unsafe_allow_html=True)
   st.caption(f'{totally:,.0f} totally damaged · {partially:,.0f} partially damaged')
   bars(by_area(d,'Damage Houses ',{'Totally':4,'Partially':5}).melt('Municipality',var_name='Damage',value_name='Houses'),'Municipality','Houses','Damage by '+area_label,series='Damage',compact=True)
  with st.container(border=True,key='overview_panel_5'):
   f=d['Roads and Bridges'];status=f.iloc[:,7].fillna('').astype(str).map(lambda x:'Not passable' if 'NPATV' in x.upper() else 'Passable to light vehicles' if 'PTLV' in x.upper() else 'Passable to all vehicles' if 'PATV' in x.upper() else x)
   v=status.value_counts();bars(pd.DataFrame({'Status':v.index,'Routes':v.values}),'Status','Routes','Road and Bridge Access',compact=True)
  with st.container(border=True,key='overview_panel_6'):
   st.subheader('Casualty Summary')
   st.markdown('<style>.sitrep-table th:not(:first-child){text-align:right}.table-wrap{margin-bottom:10px}</style>',unsafe_allow_html=True)
   table(pd.DataFrame([['Validated',num(d,'Cassualties version 2',4),num(d,'Cassualties version 2',5),num(d,'Cassualties version 2',6)],['For Validation',num(d,'Cassualties version 2',7),num(d,'Cassualties version 2',8),num(d,'Cassualties version 2',9)]],columns=['Status','Dead','Injured','Missing']))
