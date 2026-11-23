import base64
from io import BytesIO
from PIL import Image
import streamlit as st
import pandas as pd
from ..data import records
from ..ui import table

def render(d):
 st.subheader('Generate SitRep PDF')
 main=d['Main Spot']
 event=str(main.iloc[0,0]) if not main.empty else 'Event'
 default_no=str(main.iloc[0,3]) if not main.empty else ''
 report_no=st.text_input('Report number',value=default_no,key='pdf_report_number')
 scope=st.session_state.get('selected_region','All Regions')
 system_timestamp=st.text_input('SOCOCA update date and time',value=st.session_state.report_meta.get('system_timestamp',''),placeholder='2026-10-21 14:57',key='pdf_system_timestamp',help='Enter the exact timestamp shown in SOCOCA (YYYY-MM-DD HH:MM). Leave blank to use the uploaded SitRep timestamp.')
 parsed_timestamp=None
 invalid_timestamp=False
 if system_timestamp.strip():
  from datetime import datetime
  try:
   parsed_timestamp=datetime.strptime(system_timestamp.strip(),'%Y-%m-%d %H:%M')
  except ValueError:
   invalid_timestamp=True
   st.error('Enter the SOCOCA timestamp as YYYY-MM-DD HH:MM.')
 narrative=st.text_area('Situation chronology / narrative',placeholder='Enter verified event chronology or landfall information. Leave blank to show Not reported.',key='pdf_narrative',value=st.session_state.report_meta.get('narrative',''))
 include=st.checkbox('Include detailed record annexes',value=True,key='pdf_include_annexes')
 st.subheader('Report heading')
 meta=st.session_state.report_meta
 organization=st.text_input('Organization / main heading (required)',value=meta.get('organization',''),key='pdf_heading_main')
 with st.expander('Optional letterhead details'):
  upper=st.text_input('Top heading',value=meta.get('upper_heading',''),key='pdf_heading_upper')
  address=st.text_input('Office / address / subtitle',value=meta.get('address',''),key='pdf_heading_address')
  logo=st.file_uploader('Logo or full-width letterhead (PNG / JPG)',type=['png','jpg','jpeg'],key='pdf_heading_logo')
  full=st.checkbox('Use image as a full-width letterhead',value=meta.get('full_letterhead',False),key='pdf_heading_full')
  remove=st.checkbox('Remove saved image',key='pdf_heading_remove') if meta.get('logo') else False
  if meta.get('logo') and not remove:
   st.image(base64.b64decode(meta['logo']),width='stretch' if full else 120)
 if not organization.strip():
  st.caption('Enter the main heading to enable PDF generation.')
 if st.button('Generate SitRep PDF',type='primary',key='generate_sitrep_pdf',disabled=not organization.strip() or invalid_timestamp):
  heading={**meta,'organization':organization.strip(),'upper_heading':upper.strip(),'address':address.strip(),'full_letterhead':full,'narrative':narrative,'system_timestamp':system_timestamp.strip()}
  try:
   if remove:
    heading['logo']=''
   elif logo:
    raw=logo.getvalue()
    with Image.open(BytesIO(raw)) as image:
     image.verify()
    heading['logo']=base64.b64encode(raw).decode()
  except (OSError,ValueError,Image.DecompressionBombError):
   st.error('The letterhead image could not be read. Choose a valid PNG or JPG.')
  else:
   from ..sitrep_pdf import generate_sitrep
   with st.spinner('Preparing SitRep PDF...'):
    payload=generate_sitrep(d,report_no,scope,narrative,include,heading,update_timestamp=parsed_timestamp)
   from ..workspaces import save_report
   try:save_report(st.session_state.report_id,st.session_state.book,heading)
   except ValueError as exc:
    st.error(str(exc));return
   meta.update(heading)
   safe_event=''.join(c if c.isalnum() else '_' for c in event)
   st.download_button('Download SitRep PDF',payload,file_name=f'{safe_event}_SitRep_{report_no}_Portrait.pdf',mime='application/pdf',key='download_sitrep_pdf')
 st.divider()
 from ..response_summary import totals
 with st.expander('Response and impact summary'):
  summary=pd.DataFrame(totals(d))
  if summary.empty:
   st.caption('No summary data for this selection.')
  else:
   st.dataframe(summary,hide_index=True,width='stretch')
   st.download_button('Download Summary CSV',summary.to_csv(index=False).encode(),'SitRep_Summary.csv','text/csv')
 with st.expander('Excel source records'):
  sections=[name for name, frame in d.items() if not frame.empty]
  if sections:
   name=st.selectbox('Source table',sections,key='pdf_source_table')
   table(records(d,name))
  else:
   st.caption('No source records for this selection.')

 if st.session_state.report_meta.get('source_files'):
  with st.expander('Original uploaded files — unchanged headers'):
   for name,payload in st.session_state.report_meta['source_files'].items():
    st.download_button('Download '+name,base64.b64decode(payload),file_name=name,key='source_download_'+name)
