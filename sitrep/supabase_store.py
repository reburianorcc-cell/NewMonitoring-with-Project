"""Server-side Supabase Postgres storage for shared SitRep workspaces."""
import json
import os

import pandas as pd


def setting(name):
    if value := os.environ.get(name):
        return value
    import streamlit as st
    from streamlit.errors import StreamlitSecretNotFoundError
    try:
        return st.secrets.get(name, '')
    except StreamlitSecretNotFoundError:
        return ''


def database_url():
    # Reuse Streamlit's existing SQL connection; no second database is needed.
    value = setting('SITREP_DATABASE_URL') or setting('DATABASE_URL')
    if not value:
        import streamlit as st
        from streamlit.errors import StreamlitSecretNotFoundError
        try:
            value = st.secrets.get('connections', {}).get('postgres', {}).get('url', '')
        except StreamlitSecretNotFoundError:
            value = ''
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Database connection missing. Keep your existing [connections.postgres] url in Streamlit Secrets, then restart the app.')
    value = value.strip()
    # SQLAlchemy URLs used by st.connection also work with our psycopg driver.
    for prefix in ('postgresql+psycopg2://', 'postgresql+psycopg://'):
        if value.startswith(prefix):
            value = 'postgresql://' + value[len(prefix):]
    if not value.startswith(('postgresql://', 'postgres://')):
        raise ValueError('The postgres connection URL must be a PostgreSQL connection string.')
    return value


def enabled():
    database_url()
    return True


def query(sql, args=(), *, fetch=False):
    import psycopg
    try:
        with psycopg.connect(database_url(), connect_timeout=8,
                             sslmode='require') as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, args)
                return cursor.fetchall() if fetch else cursor.rowcount
    except psycopg.errors.UniqueViolation as exc:
        raise ValueError('A dashboard or SitRep with that name already exists.') from None
    except psycopg.Error as exc:
        raise ValueError('Supabase could not complete the request. Check the database connection and permissions, then retry.') from None


def encode_book(book):
    return {name: json.loads(frame.to_json(orient='split', date_format='iso', double_precision=15))
            for name, frame in book.items()}


def decode_book(book):
    return {name: pd.DataFrame(**data) for name, data in book.items()}


def dashboards():
    return query("select replace(id::text, '-', ''), name from sitrep.dashboards order by lower(name)", fetch=True)


def reports(dashboard_id):
    return query("select replace(id::text, '-', ''), name from sitrep.reports where dashboard_id=%s::uuid order by lower(name)", (dashboard_id,), fetch=True)


def create_dashboard(key, name):
    query('insert into sitrep.dashboards (id, name) values (%s::uuid, %s)', (key, name))


def create_report(key, report):
    query('insert into sitrep.reports (id, dashboard_id, name, book, meta) values (%s::uuid, %s::uuid, %s, %s::jsonb, %s::jsonb)',
          (key, report['dashboard_id'], report['name'], json.dumps(encode_book(report['book'])), json.dumps(report['meta'])))


def load_report(key):
    rows = query('select book, meta from sitrep.reports where id=%s::uuid', (key,), fetch=True)
    if not rows:
        raise ValueError('This SitRep is no longer available.')
    book, meta = rows[0]
    return decode_book(book), meta


def save_report(key, book, meta, uploaded_files=None):
    import psycopg
    try:
        with psycopg.connect(database_url(), connect_timeout=8, sslmode='require') as conn:
            with conn.cursor() as cursor:
                cursor.execute('update sitrep.reports set book=%s::jsonb, meta=%s::jsonb, updated_at=now() where id=%s::uuid returning dashboard_id, name',
                               (json.dumps(encode_book(book)), json.dumps(meta), key))
                report=cursor.fetchone()
                if not report:raise ValueError('This SitRep is no longer available.')
                if uploaded_files is not None:
                    cursor.execute('select name from sitrep.dashboards where id=%s', (report[0],))
                    dashboard=cursor.fetchone()[0]
                    cursor.execute("insert into sitrep.activity_history (action,dashboard_name,report_name,details) values ('upload',%s,%s,%s::jsonb)",
                                   (dashboard,report[1],json.dumps({'files':list(uploaded_files)})))
    except psycopg.Error:
        raise ValueError('Save failed. Check the database connection, permissions, and run dashboard_history_setup.sql. No changes were committed.') from None


def activity_history():
    return query('select created_at, action, dashboard_name, report_name, details from sitrep.activity_history order by created_at desc, id desc limit 500',fetch=True)


def delete_dashboard(key):
    """Remove children and parent atomically; lock parent against new reports."""
    import psycopg
    try:
        with psycopg.connect(database_url(), connect_timeout=8, sslmode='require') as conn:
            with conn.cursor() as cursor:
                cursor.execute('select name from sitrep.dashboards where id=%s::uuid for update', (key,))
                dashboard=cursor.fetchone()
                if not dashboard:
                    raise ValueError('This dashboard is no longer available.')
                cursor.execute('select count(*) from sitrep.reports where dashboard_id=%s::uuid', (key,))
                count=cursor.fetchone()[0]
                cursor.execute("insert into sitrep.activity_history (action,dashboard_name,details) values ('delete_dashboard',%s,%s::jsonb)", (dashboard[0],json.dumps({'sitrep_count':count})))
                cursor.execute('delete from sitrep.reports where dashboard_id=%s::uuid', (key,))
                cursor.execute('delete from sitrep.dashboards where id=%s::uuid', (key,))
    except psycopg.Error:
        raise ValueError('Dashboard deletion failed. Check the database connection and DELETE permissions. No changes were committed.') from None


def rename_dashboard(key, name):
    if not query('update sitrep.dashboards set name=%s where id=%s::uuid', (name,key)):
        raise ValueError('This dashboard is no longer available.')
