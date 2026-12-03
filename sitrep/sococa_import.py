"""Adapt SOCOCA exports without requiring source-header edits.

Duplicate labels use their exported order: validated casualties precede
for-validation casualties, and inside-EC measures precede outside-EC measures.
"""
import re
from collections import defaultdict
import pandas as pd
from .workspaces import blank_book

def norm(x):return re.sub('[^a-z0-9]','',str(x).lower())
SECTIONS={norm(k):k for k in blank_book()}
SECTIONS.update({'casualtiesversion2':'Cassualties version 2','damagedhouses':'Damage Houses ','damagedtoinfrastructure':'Damage to Infrastructure','statusofseaports':'Status Seaports','situationalreport':'Main Spot','otherdamagedassets':'Other Damages Assets'})

def parse_sococa(raw,label):
    headers=[str(x).strip() if pd.notna(x) else '' for x in raw.iloc[0]]
    original_headers=list(headers)
    # SOCOCA Item-list exports repeat parent metadata before the child section.
    data=raw.iloc[1:].dropna(how='all').reset_index(drop=True).copy()
    if len(headers)>14 and norm(headers[0])=='id' and norm(headers[9])=='itemname':
        sections=[str(v).strip() for v in data.iloc[:,9].dropna() if norm(v) in SECTIONS]
        if not sections:raise ValueError('No recognized item section in '+label)
        unique={SECTIONS[norm(v)] for v in sections}
        if len(unique)!=1:raise ValueError('Mixed item sections in '+label)
        section=next(iter(unique))
        data=data.loc[data.iloc[:,9].map(norm).eq(norm(sections[0]))].reset_index(drop=True)
        raw=pd.concat([raw.iloc[:1],data],ignore_index=True)
        # Parent event metadata cannot consume child item labels.
        headers[1]='Parent item name'
        headers[3]='Parent spot name'
        headers[9]='Item name ('+section+')'
        headers[10]='SpotName'
    marker=[i for i,x in enumerate(headers) if re.match(r'(Item|Spot) name\s*\(',x,re.I)]
    if not marker:return None
    match=re.search(r'\((.*?)\)',headers[marker[0]])
    section=SECTIONS.get(norm(match.group(1))) if match else None
    if match and norm(match.group(1))=='responseclusters':return None
    if not section:raise ValueError('Unknown SOCOCA section: '+headers[marker[0]])
    data=raw.iloc[1:].dropna(how='all').reset_index(drop=True).copy()
    # SOCOCA child rows omit repeated parent fields. Fill only parent metadata,
    # never child measures, locations or operational facts.
    for i,h in enumerate(headers[:marker[0]+1]):
        if norm(h) in {'itemid','itemname','spotid','spotname','address','registrant'}:
            data[i]=data[i].astype('string').ffill()
    expected=[c for c in blank_book()[section].columns if not c.startswith('_')]
    positions=defaultdict(list)
    for i,h in enumerate(headers):positions[norm(h)].append(i)
    used=set();out=pd.DataFrame(index=data.index)
    aliases={'changer':'Registrant','Municipality':'Municipal','Class Suspension | RMARKS':'REMARKS','Work Suspension | RMARKS':'REMARKS','Update date and time':'Updated date and time','Outside Evacuation Centers | Perscons Now':'Perscons Now'}
    # Each repeated field is consumed left to right, keeping the original block order.
    for col in expected:
        key=norm(col.split('|')[-1]);choices=[i for i in positions[key] if i not in used]
        if col=='ItemName' and marker:choices=[marker[0]]
        if not choices and 'Persons NOW' in col and 'Outside' in col:choices=[i for i in positions['persconsnow'] if i not in used]
        if not choices and col in aliases:choices=[i for i in positions[norm(aliases[col])] if i not in used]
        if choices:
            i=choices[0];used.add(i);out[col]=data.iloc[:,i]
        else:out[col]=None
    # Retain original export labels verbatim, including duplicates, in source view.
    source=data.copy();source.columns=original_headers
    # Also retain every unmapped field in the adapted table with a unique label.
    for i,h in enumerate(headers):
        if i in used:continue
        key=h or 'Column '+str(i+1)
        while key in out:key+=' (source)'
        out[key]=data.iloc[:,i]
    numeric={
        'Affected population':list(range(4,17)),
        'Cassualties version 2':list(range(4,10)),
        'Damage Houses ':[4,5,6],
        'Damage to Infrastructure':[7,9,11],
        'Status of Airports':[6], 'Status Seaports':[6],
        'Communication Lines':list(range(10,19)),
        'Other Damages Assets':[7,8],
    }
    for i in numeric.get(section,[]):
        col=expected[i]
        clean=out[col].astype('string').str.replace(',','',regex=False).str.strip().replace('',pd.NA)
        values=pd.to_numeric(clean,errors='coerce')
        if (clean.notna() & values.isna()).any():
            raise ValueError('Invalid numeric value in '+col+'; correct that value in the source file.')
        out[col]=values
    out['_region']=out['Region'].astype('string').str.strip().str.upper().replace('',pd.NA).fillna('Not specified') if 'Region' in out else 'Not specified'
    from .geography import normalized
    out=normalized(out)
    out['_municipality']=out['_geo_city'].replace('', 'Not reported')
    out.attrs['original_headers']=original_headers
    out.attrs['original_rows']=source.values.tolist()
    if section=='Main Spot' and len(out)!=1:raise ValueError('Main Spot must contain exactly one event.')
    return section,out
