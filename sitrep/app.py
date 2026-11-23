import importlib
import streamlit as st
from .workspaces import blank_book,picker
from .ui import CSS,header

NAV={'Overview':'overview','Calamity Status':'calamity_status','Affected Areas':'affected_areas','Evacuation Centers':'evacuation_centers','Population':'population','Infrastructure':'infrastructure','Resources & Needs':'resources_needs','Timeline & Updates':'timeline_updates','Reports':'reports','Settings':'settings'}


def render():
 st.markdown(CSS,unsafe_allow_html=True)
 st.markdown('<style>[data-testid=stVerticalBlockBorderWrapper]>div{background:#fff!important} .block-container{padding-top:1rem} [data-testid=stExpander]{background:white;border-radius:9px} </style>',unsafe_allow_html=True)
 if st.session_state.pop('reset_workspace_after_delete',False):
  for key in ('dashboard_id','report_id','loaded_report','report_meta','delete_dashboard_target'):
   st.session_state.pop(key,None)
  st.session_state.book=blank_book()
 if 'pending_report_selection' in st.session_state:
  st.session_state.report_id=st.session_state.pop('pending_report_selection')
  st.session_state.pop('loaded_report',None)
 if 'book' not in st.session_state:st.session_state.book=blank_book()
 if 'page' not in st.session_state:st.session_state.page='overview'
 if st.session_state.page=='data_upload':st.session_state.page='settings'
 with st.sidebar:
  icons=['home','warning','map','house','groups','construction','inventory_2','schedule','description','settings']
  for (label,page),nav_icon in zip(NAV.items(),icons):
   st.button(label,icon=f':material/{nav_icon}:',key=f'sitrep_nav_{page}',width='stretch',type='primary' if st.session_state.page==page else 'secondary',on_click=_select_page,args=(page,))
 with st.container(key='report_header'):
  title_col,dashboard_col,sitrep_col=st.columns([3,1.35,1],vertical_alignment='center')
  with title_col:
   header(next((k.upper() for k,v in NAV.items() if v==st.session_state.page),'OVERVIEW'))
  try:
   picker(dashboard_col,sitrep_col)
  except ValueError as exc:
   st.error(str(exc));st.stop()
 province=st.session_state.get('report_meta',{}).get('province','')
 if province:st.caption('Province • '+province)
 book=st.session_state.book
 if st.session_state.page=='settings':
  importlib.import_module(f'{__package__}.sections.settings').render(book)
 elif not st.session_state.get('report_id'):
  st.info('Open Settings to create a dashboard and its first SitRep.')
 else:
  a,spacer=st.columns([2,4],vertical_alignment="bottom")
  municipalities=sorted({m for f in book.values() if '_region' in f for m in f._region.dropna() if m!='Not specified'})
  with a:mun=st.selectbox('Region',['All Regions']+municipalities)
  st.session_state.selected_region=mun
  st.caption('Selected SitRep • '+str(book['Main Spot'].iloc[0,2]) if not book['Main Spot'].empty else 'Selected SitRep')
  d={k:(f.loc[f._region.eq(mun)].copy() if mun!='All Regions' and '_region' in f and k!='Main Spot' else f.copy()) for k,f in book.items()}
  if st.session_state.page!='reports' and not any(not f.empty for k,f in d.items() if k!='Main Spot'):
   st.info('No section data yet. Upload CSV or Excel files in Settings for this SitRep.')
  else:
   importlib.import_module(f'{__package__}.sections.{st.session_state.page}').render(d)


def _select_page(page):
 st.session_state.page=page
