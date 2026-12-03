import streamlit as st
from ..charts import source

def render(d):
 area_label=st.session_state.get('geo_group_label','City/Municipality')
 st.subheader('Incident Updates')
 f=d['Related Incidents']
 if f.empty:st.info('No incident updates for this selection.')
 for _,row in f.iterrows():
  with st.container(border=True):
   st.subheader(str(row.iloc[4])+' • '+str(row.get('_municipality','')))
   st.caption(str(row.iloc[5])+' | '+str(row.iloc[6]))
   st.write(str(row.iloc[7]));st.write('Actions: '+str(row.iloc[8]))
   st.caption('Status: '+str(row.iloc[10]))
 st.caption('This workbook is a reporting snapshot, not a historical series of SitReps.')
 for name in ['Related Incidents','Class Suspension','Work Suspension','Power','Water Supply']:source(d,name)
