"""Shared, auditable response totals for the dashboard and PDF."""
import pandas as pd

CATEGORIES = {
 'Food and Non-Food Items': 'inventory_2',
 'Camp Management': 'house',
 'Health': 'medical_services',
 'Logistics': 'local_shipping',
 'Education': 'school',
 'Emergency Telecommunications': 'cell_tower',
 'Search, Rescue and Retrieval': 'search',
 'Law and Order': 'shield',
 'Debris Clearing and Civil Works': 'construction',
 'Population and Housing': 'groups',
 'Infrastructure and Services': 'construction',
 'Related Incidents': 'warning',
 'Work Suspension': 'work',
}
COLUMNS = ['Record ID','Category','Metric','Value','Unit','Region','As of']

def validate_response(frame):
    missing=set(COLUMNS)-set(frame.columns)
    if missing: raise ValueError('Missing response columns: '+', '.join(sorted(missing)))
    optional=[c for c in ('Remarks','Details') if c in frame]
    f=frame[COLUMNS+optional].copy().dropna(how='all')
    f['Category']=f['Category'].replace({'Camp Coordination and Camp Management (CCCM) and Internally Displaced Persons Protection (IDPP)':'Camp Management'})
    for c in ['Record ID','Category','Metric','Unit','Region','As of']:
        if f[c].isna().any() or f[c].astype(str).str.strip().eq('').any():
            raise ValueError(c+' must be filled in every response row.')
        f[c]=f[c].astype(str).str.strip()
    if f['Record ID'].duplicated().any(): raise ValueError('Record IDs must be unique.')
    if not f.Category.isin(CATEGORIES).all(): raise ValueError('Use the category names in the template.')
    values=pd.to_numeric(f.Value.astype(str).str.replace(',','',regex=False),errors='coerce')
    if values.isna().any() or (~values.map(lambda v: float('-inf')<v<float('inf'))).any() or values.lt(0).any():
        raise ValueError('Value must contain finite, non-negative numbers; leave unreported metrics out.')
    f['Value']=values
    if pd.to_datetime(f['As of'],errors='coerce').isna().any(): raise ValueError('As of must be a valid date, preferably YYYY-MM-DD.')
    for key,g in f.groupby(['Category','Metric']):
        if g.Unit.nunique()!=1: raise ValueError('Use one unit per metric: '+str(key))
    if f['As of'].nunique()>1: raise ValueError('Upload one reporting snapshot only; do not sum successive cumulative updates.')
    return f

def totals(book):
    f=book.get('Response Clusters',pd.DataFrame())
    result=[]
    if not f.empty:
        f=validate_response(f)
        for (category,metric,unit),g in f.groupby(['Category','Metric','Unit'],sort=False):
            result.append(dict(category=category,metric=metric,value=g.Value.sum(),unit=unit,
                source='Response Clusters',remarks='; '.join(dict.fromkeys(str(v).strip() for col in ('Remarks','Details') if col in g for v in g[col].dropna() if str(v).strip())),calculation=' + '.join(f'{v:,.2f}'.rstrip('0').rstrip('.') for v in g.Value)+' = '+f'{g.Value.sum():,.2f}'.rstrip('0').rstrip('.'),rows=len(g)))
    # Existing population worksheet supplies camp totals until an explicit response metric is supplied.
    pop=book.get('Affected population',pd.DataFrame())
    for metric,col,unit in [('Open evacuation centers',8,'centers'),('Families inside ECs (NOW)',10,'families'),('Persons inside ECs (NOW)',12,'persons')]:
        if not f.empty and f.Category.eq('Camp Management').any():continue
        if pop.empty or len(pop.columns)<=col:continue
        vals=pd.to_numeric(pop.iloc[:,col],errors='coerce').dropna()
        if not vals.empty:
            result.append(dict(category='Camp Management',metric=metric,value=vals.sum(),unit=unit,source='Affected population / '+str(pop.columns[col]),calculation=' + '.join(f'{v:,.0f}' for v in vals)+' = '+f'{vals.sum():,.0f}',rows=len(vals)))
    from .impact_summary import derive
    result.extend(derive(book))
    return result

def display_value(row):
    n=f'{row["value"]:,.2f}'.rstrip('0').rstrip('.')
    unit={'days':'day','records':'record','persons':'person','families':'family','centers':'center','assets':'asset','houses':'house','sites':'site'}.get(row['unit'],row['unit']) if row['value']==1 else row['unit']
    return ('₱'+n if unit.upper()=='PHP' else n+' '+unit)

def render(book):
    import streamlit as st
    rows=totals(book)
    st.subheader('Response and Impact Summary')
    st.caption('Computed from the selected tables. Missing metrics are not reported; zero is displayed only when supplied.')
    for category,icon in CATEGORIES.items():
        with st.container(border=True):
            st.subheader(category,icon=f':material/{icon}:')
            values=[r for r in rows if r['category']==category]
            if not values:st.caption('Not reported')
            else:
                for r in values:st.write(f'**{display_value(r)}** — {r["metric"]}')
    with st.expander('Computation details and sources'):
        st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
