"""Location normalization and scoped views; never infer locations from names."""
import re
import pandas as pd

LEVELS=('Region','Province','City/Municipality','Barangay')
FIELDS=('_geo_region','_geo_province','_geo_city','_geo_barangay')
ALIASES=({'region','regionname'}, {'province','provincename'},
         {'municipality','municipal','city','citymunicipality','municipalitycity','citymunicipalityname'},
         {'barangay','brgy','barangayname'})
UNKNOWN='Not reported'

def clean(value):
    if pd.isna(value):return ''
    value=str(value).strip()
    return '' if value.casefold() in {'','-','n/a','na','none','nan','<na>','not specified','not reported'} else value

def normalized(frame):
    f=frame.copy()
    for field,aliases in zip(FIELDS,ALIASES):
        candidates=[c for c in f.columns if not str(c).startswith('_') and re.sub('[^a-z0-9]','',str(c).lower().split('|')[-1]) in aliases]
        values=pd.Series('',index=f.index,dtype='string')
        for col in candidates:
            v=f[col].map(clean).astype('string')
            values=values.mask(values.eq(''),v)
        f[field]=values
    # Old books retain actual region here, but the old municipality helper was regional.
    if '_region' in f:
        f[FIELDS[0]]=f[FIELDS[0]].mask(f[FIELDS[0]].eq(''),f['_region'].map(clean))
    f['_region']=f[FIELDS[0]].replace('', 'Not specified')
    return f

def filtered(frame,selection):
    f=normalized(frame)
    for field,value in selection.items():
        if field in FIELDS and clean(value):
            f=f.loc[f[field].str.casefold().eq(clean(value).casefold())]
    return f.copy()

def options(book,field,selection):
    values=set()
    for name,f in book.items():
        if name=='Main Spot':continue
        part=filtered(f,selection)
        values.update(v for v in part[field] if v)
    return sorted(values,key=str.casefold)

def scoped_book(book,selection,group_field):
    out={}
    for name,f in book.items():
        part=normalized(f) if name=='Main Spot' else filtered(f,selection)
        part['_municipality']=part[group_field].replace('',UNKNOWN)
        part.attrs['geographic_label']=LEVELS[FIELDS.index(group_field)]
        out[name]=part
    return out

def automatic_group(book,selection=None):
    """First geographic branch, otherwise deepest known level, within scope."""
    selection=selection or {}
    start=max((FIELDS.index(f) for f in selection if f in FIELDS and clean(selection[f])),default=-1)+1
    available=[]
    for i in range(min(start,3),4):
        values=options(book,FIELDS[i],selection)
        if values:
            available.append(i)
            if len(values)>1:return i
    if available:return available[-1]
    # Never pretend regional totals are municipality data.
    for i in range(min(start-1,3),-1,-1):
        if options(book,FIELDS[i],selection):return i
    return 2


def location_controls(book,meta,report_id):
    import streamlit as st
    scope=meta.get('location_scope',{})
    selected={field:clean(scope.get(field,'')) for field in FIELDS if clean(scope.get(field,''))}
    columns=st.columns(4)
    for i,(label,field,col) in enumerate(zip(LEVELS,FIELDS,columns)):
        if field in selected:
            with col:st.text_input(label,value=selected[field],disabled=True,key=f'geo_fixed_{report_id}_{i}_{selected[field]}')
            continue
        choices=options(book,field,selected)
        key=f'geo_filter_{report_id}_{i}'
        if st.session_state.get(key) not in ['All']+choices:st.session_state[key]='All'
        with col:value=st.selectbox(label,['All']+choices,key=key)
        if value!='All':selected[field]=value
    group=automatic_group(book,selected)
    st.session_state.geo_group_label=LEVELS[group]
    st.session_state.selected_region=' / '.join(selected.get(f,'') for f in FIELDS if selected.get(f)) or 'All locations'
    st.caption('Automatic view • Scope: '+st.session_state.selected_region+' • Breakdown: '+LEVELS[group])
    st.caption('Only records with matching location fields are included. Unreported local values are not inferred from regional totals.')
    return scoped_book(book,selected,FIELDS[group])
