import base64
from pathlib import Path
import streamlit as st
import pandas as pd
from ..auto_upload import prepare_batch
from ..workspaces import save_report
from ..upload_files import source_map,remove_file


def saved_uploads():
    meta=st.session_state.report_meta
    sources=meta.get('source_files',{})
    if not sources:return
    with st.expander('Saved uploads',expanded=True):
        name=st.selectbox('Uploaded file',sorted(sources),key='upload_saved_file')
        st.download_button('Download original',base64.b64decode(sources[name]),file_name=name,key='upload_saved_download')
        tracked=any(name in files for files in meta.get('active_upload_sources',{}).values())
        if tracked:
            st.caption('Deleting this file also removes its data from the active sections it supplied.')
        else:
            st.caption('This file is not linked to an active section. Deleting it removes the original file only.')
        confirm=st.checkbox('Confirm deletion of '+name,key='upload_delete_confirm_'+name)
        if st.button('Delete upload',disabled=not confirm,key='upload_delete_saved'):
            try:
                book,updated=remove_file(st.session_state.book,meta,name)
                save_report(st.session_state.report_id,book,updated)
            except ValueError as exc:
                st.error(str(exc));return
            st.session_state.book=book
            st.session_state.report_meta=updated
            st.session_state['upload_delete_notice']=name+' deleted.'
            st.rerun()


def render(d):
    from ..supabase_store import enabled
    st.caption('Uploads are saved to the selected SitRep.' if enabled() else 'Temporary uploads for the selected SitRep. Refreshing clears them.')
    if notice:=st.session_state.pop('upload_delete_notice',None):st.success(notice)
    saved_uploads()
    st.write('Upload all your CSV and Excel files together, or add them one at a time. All files and all Excel worksheets are read automatically.')
    template=Path(__file__).resolve().parents[1]/'templates'/'Response_Clusters_template.csv'
    st.download_button('Download Response Clusters CSV template',template.read_bytes(),
                       file_name=template.name,mime='text/csv',key='upload_response_template')
    files=st.file_uploader('CSV / Excel files',type=['csv','xlsx'],accept_multiple_files=True,key='upload_all_files')
    if not files:return
    incoming,summary,errors=prepare_batch([(f.name,f.getvalue()) for f in files])
    st.dataframe(pd.DataFrame(summary),hide_index=True,width='stretch')
    for error in errors:st.error(error)
    for name,frame in incoming.items():
        with st.expander(name+f' — {len(frame)} rows'):
            st.dataframe(frame.drop(columns=['_region','_municipality'],errors='ignore'),hide_index=True,width='stretch')
    st.caption('Files matched to the same section are combined. Applying replaces the affected sections only; other sections remain unchanged. Unmatched tables are preserved in Reports and PDF annexes, but do not contribute to calculated charts.')
    if errors:
        st.warning('No files applied. Resolve the errors above and upload again.');return
    if st.button('Apply all uploaded files',type='primary'):
        if 'Main Spot' in incoming and not incoming['Main Spot'].empty:
            old=d.get('Main Spot')
            col='Update date and time'
            if old is not None and not old.empty and incoming['Main Spot'][col].isna().all():
                incoming['Main Spot'][col]=old.iloc[0][col]
        current_book=st.session_state.book
        previous=st.session_state.report_meta
        try:
            for file in files:
                if file.name in previous.get('source_files',{}):
                    current_book,previous=remove_file(current_book,previous,file.name)
        except ValueError as exc:
            st.error(str(exc));return
        sources=dict(previous.get('source_files',{}))
        for file in files:sources[file.name]=base64.b64encode(file.getvalue()).decode()
        active={**previous.get('active_upload_sources',{}),**source_map([f.name for f in files],summary)}
        meta={**previous,'source_files':sources,'active_upload_sources':active}
        if 'Main Spot' in incoming and 'original_main_spot' not in previous:
            spot=d.get('Main Spot')
            if spot is not None and not spot.empty:
                import json
                meta['original_main_spot']=json.loads(spot.iloc[0].to_json(date_format='iso'))
        stale={'Uploaded: '+row['File / worksheet'] for row in summary}
        current={k:v for k,v in current_book.items() if k not in stale}
        book={**current,**incoming}
        try:save_report(st.session_state.report_id,book,meta,uploaded_files=[f.name for f in files])
        except ValueError as exc:
            st.error(str(exc));return
        st.session_state.book=book
        st.session_state.report_meta=meta
        st.success(f'Applied {len(summary)} files / worksheets to this SitRep.')
