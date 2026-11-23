import streamlit as st
from ..workspaces import create_dashboard,create_report,dashboards,delete_dashboard,reports,rename_dashboard
from .data_upload import render as render_upload


def render(book):
    if st.session_state.pop('dashboard_deleted_notice',False):
        st.success('Dashboard and its SitReps and uploaded files deleted.')
    if st.session_state.pop('dashboard_renamed_notice',False):st.success('Dashboard name updated.')
    ds=dashboards()
    manage_tab,upload_tab,history_tab,delete_tab=st.tabs(['Manage','Data Upload','History','Delete Dashboard'])
    with manage_tab:
        st.subheader('Dashboards and SitReps')
        did=st.session_state.get('dashboard_id')
        if did not in dict(ds):did=None
        options=['Create SitRep','Create dashboard','Rename dashboard'] if did else ['Create dashboard']
        manage_action=st.selectbox('Action',options,key='manage_action')
        if manage_action=="Create dashboard":
            with st.form('new_dashboard'):
                name=st.text_input('New dashboard name',placeholder='Camarines Norte')
                if st.form_submit_button('Create dashboard'):
                    try:create_dashboard(name);st.rerun()
                    except ValueError as exc:st.error(str(exc))
        if manage_action=="Create SitRep" and did:
            with st.container(border=True):
                st.caption('CREATING SITREP UNDER DASHBOARD')
                st.subheader(dict(ds)[did])
                st.caption('The new SitRep will be saved here. Change the Dashboard selector at the top to use another dashboard.')
            with st.form('new_report'):
                name=st.text_input('SitRep name',placeholder='Typhoon Example — SitRep 01')
                event=st.text_input('Event / typhoon name')
                number=st.text_input('SitRep number',value='1')
                updated=st.date_input('Report date')
                if st.form_submit_button('Create blank SitRep'):
                    try:
                        rid=create_report(did,name,event,number,updated)
                        st.session_state.pending_report_selection=rid
                        st.rerun()
                    except ValueError as exc:st.error(str(exc))
        if manage_action=="Rename dashboard" and did:
            with st.container(border=True):
                st.subheader('Rename dashboard')
                rename_id=did
                with st.form('rename_dashboard_'+rename_id):
                    new_name=st.text_input('Updated dashboard name',value=dict(ds)[rename_id])
                    if st.form_submit_button('Save dashboard name'):
                        try:
                            rename_dashboard(rename_id,new_name)
                            st.session_state.dashboard_renamed_notice=True
                            st.rerun()
                        except ValueError as exc:st.error(str(exc))
        if manage_action=='Create SitRep' and st.session_state.get("report_id"):
            with st.expander('SitRep province',expanded=not bool(st.session_state.report_meta.get('province'))):
                with st.form('edit_report_province'):
                    province=st.text_input('Province',value=st.session_state.report_meta.get('province',''),placeholder='e.g. Camarines Norte')
                    if st.form_submit_button('Save province'):
                        if not province.strip():st.error('Enter the province this SitRep is for.')
                        else:
                            from ..workspaces import save_report
                            meta=dict(st.session_state.report_meta,province=province.strip())
                            try:
                                save_report(st.session_state.report_id,book,meta)
                                st.session_state.report_meta=meta
                                st.success('Province saved.')
                            except ValueError as exc:st.error(str(exc))
    with upload_tab:
        st.subheader('Data Upload')
        if st.session_state.get('report_id'):
            selected_dashboard=st.session_state.get('dashboard_id')
            selected_report=st.session_state.report_id
            st.info('Upload destination: '+dict(ds).get(selected_dashboard,'')+' → '+dict(reports(selected_dashboard)).get(selected_report,''))
            render_upload(book)
        else:
            st.info('Select or create a SitRep in Manage before uploading data.')
    with history_tab:
        st.subheader('Activity History')
        with st.container(border=True):
            import pandas as pd
            from ..supabase_store import activity_history
            try:
                rows=activity_history()
                if rows:
                    history=pd.DataFrame(rows,columns=['Time','Action','Dashboard','SitRep','Details'])
                    history['Time']=pd.to_datetime(history['Time'],utc=True).dt.tz_convert('Asia/Manila').dt.strftime('%Y-%m-%d %H:%M:%S')
                    action=st.selectbox('History action',['All','upload','delete_dashboard'])
                    if action!='All':history=history[history.Action.eq(action)]
                    st.caption('Latest 500 records • Philippine time. History starts after this update.')
                    st.dataframe(history,hide_index=True,width='stretch')
                else:st.info('No upload or dashboard deletion history yet.')
            except ValueError:st.info('Run dashboard_history_setup.sql in Supabase to enable activity history.')
    with delete_tab:
        st.subheader('Delete Dashboard')
        if ds:
            with st.container(border=True):
                target=st.selectbox('Dashboard to delete',[x[0] for x in ds],format_func=dict(ds).get,key='delete_dashboard_target')
                target_name=dict(ds)[target]
                st.warning(f'Deleting {target_name} permanently removes all its SitReps, uploaded files, and report settings.')
                st.caption(f'{len(reports(target))} SitRep(s) currently in this dashboard.')
                with st.form('delete_dashboard_form_'+target):
                    confirmation=st.text_input('Type the dashboard name to confirm')
                    if st.form_submit_button('Permanently delete dashboard'):
                        if confirmation!=target_name:st.error('Enter the dashboard name exactly to confirm deletion.')
                        else:
                            try:
                                delete_dashboard(target)
                                # Header widgets already rendered this run; clear them next run.
                                st.session_state.reset_workspace_after_delete=True
                                st.session_state.dashboard_deleted_notice=True
                                st.rerun()
                            except ValueError as exc:st.error(str(exc))
        else:st.info("No dashboards to delete.")
