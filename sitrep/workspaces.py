"""Dashboard and report hierarchy backed by Supabase or a local session."""
import json,uuid
from pathlib import Path
import pandas as pd
import streamlit as st
from . import supabase_store as db
ROOT=Path(__file__).parent

def blank_book():
    return {k:pd.DataFrame(columns=v) for k,v in json.loads((ROOT/'schema.json').read_text()).items()}

def store():
    import streamlit as st
    if 'temporary_dashboards' not in st.session_state:st.session_state.temporary_dashboards={}
    if 'temporary_reports' not in st.session_state:st.session_state.temporary_reports={}
    return st.session_state.temporary_dashboards,st.session_state.temporary_reports

@st.cache_data(ttl=60, show_spinner=False)
def _cached_dashboards():
    return db.dashboards()

@st.cache_data(ttl=60, show_spinner=False)
def _cached_reports(dashboard_id):
    return db.reports(dashboard_id)

def dashboards():return _cached_dashboards() if db.enabled() else list(store()[0].items())
def reports(dashboard_id):return _cached_reports(dashboard_id) if db.enabled() else [(k,v['name']) for k,v in store()[1].items() if v['dashboard_id']==dashboard_id]

def create_dashboard(name):
    name=name.strip();ds=dict(dashboards())
    if not name:raise ValueError('Enter a dashboard name.')
    if name.casefold() in [x.casefold() for x in ds.values()]:raise ValueError('This dashboard name already exists.')
    key=uuid.uuid4().hex
    if db.enabled():
        db.create_dashboard(key,name)
        _cached_dashboards.clear()
    else:store()[0][key]=name
    return key

def create_report(dashboard_id,name,event,number,updated,province=""):
    province=province.strip()
    ds=dict(dashboards())
    if dashboard_id not in ds:raise ValueError('Select a dashboard.')
    if not name.strip() or not event.strip():raise ValueError('Enter the report name and event.')
    if any(n.casefold()==name.strip().casefold() for _,n in reports(dashboard_id)):raise ValueError('This SitRep name already exists in this dashboard.')
    key=uuid.uuid4().hex;b=blank_book();f=b['Main Spot']
    row={c:None for c in f.columns};row.update({'SpotName':event.strip(),'Event:':event.strip(),'Sitrep No.':number,'Update date and time':str(updated),'_region':'Not specified','_municipality':'Not specified'})
    b['Main Spot']=pd.DataFrame([row],columns=f.columns)
    report={'dashboard_id':dashboard_id,'name':name.strip(),'book':b,'meta':{'province':province,'organization':'','upper_heading':'','address':'','logo':'','narrative':''}}
    if db.enabled():
        db.create_report(key,report)
        _cached_reports.clear()
    else:store()[1][key]=report
    return key

def load_report(key):
    if db.enabled():return db.load_report(key)
    report=store()[1][key]
    return {k:f.copy(deep=True) for k,f in report['book'].items()},dict(report['meta'])
def save_report(key,book,meta,uploaded_files=None):
    if db.enabled():return db.save_report(key,book,meta,uploaded_files=uploaded_files)
    report=store()[1][key]
    report['book']={k:f.copy(deep=True) for k,f in book.items()};report['meta']=dict(meta)

def persist():
    """Save the selected SitRep in its configured storage."""
    import streamlit as st
    save_report(st.session_state.report_id,st.session_state.book,st.session_state.report_meta)

def picker(dashboard_col,sitrep_col):
    import streamlit as st
    ds=dashboards()
    if not ds:dashboard_col.info('Create your first dashboard in Settings.');return
    did=dashboard_col.selectbox('Dashboard',[x[0] for x in ds],format_func=dict(ds).get,key='dashboard_id')
    rs=reports(did)
    if not rs:sitrep_col.info('Create a SitRep for this dashboard in Settings.');st.session_state.pop('report_id',None);return
    rid=sitrep_col.selectbox('SitRep',[x[0] for x in rs],format_func=dict(rs).get,key='report_id')
    if st.session_state.get('loaded_report')!=rid:
        st.session_state.book,st.session_state.report_meta=load_report(rid)
        st.session_state.loaded_report=rid
        for k in list(st.session_state):
            if k.startswith(('pdf_','upload_','section_file_','full_workbook_','heading_')):del st.session_state[k]


def delete_dashboard(key):
    if key not in dict(dashboards()):
        raise ValueError('This dashboard is no longer available.')
    if db.enabled():
        db.delete_dashboard(key)
        _cached_dashboards.clear()
        _cached_reports.clear()
    else:
        ds,rs=store()
        for rid in [rid for rid,r in rs.items() if r['dashboard_id']==key]:
            del rs[rid]
        del ds[key]


def rename_dashboard(key, name):
    name=name.strip()
    if not name:raise ValueError('Enter a dashboard name.')
    ds=dict(dashboards())
    if key not in ds:raise ValueError('This dashboard is no longer available.')
    if any(k!=key and n.casefold()==name.casefold() for k,n in ds.items()):
        raise ValueError('A dashboard with that name already exists.')
    if db.enabled():
        db.rename_dashboard(key,name)
        _cached_dashboards.clear()
    else:store()[0][key]=name
