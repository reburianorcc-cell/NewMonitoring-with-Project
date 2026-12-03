"""Read every input table, match headers, and preserve unmatched source columns."""
import re,json
from io import BytesIO
from pathlib import Path
from collections import Counter
import pandas as pd
from .workspaces import blank_book
from .response_summary import COLUMNS,validate_response

def norm(x):return re.sub(r'[^a-z0-9]','',str(x).lower())
def aliases(x):return {norm(x),norm(str(x).split('|')[-1])}

def schemas():
    out={k:[c for c in v.columns if not c.startswith('_')] for k,v in blank_book().items()}
    out['Response Clusters']=COLUMNS
    return out

def match(headers):
    definitions=schemas();freq=Counter(a for cols in definitions.values() for a in set(norm(str(c).split('|')[-1]) for c in cols))
    fullfreq=Counter(a for cols in definitions.values() for a in set(norm(c) for c in cols))
    candidates=[]
    for name,cols in definitions.items():
        mapping={};used=set();score=0
        for col in cols:
            exact=[i for i,h in enumerate(headers) if i not in used and norm(h)==norm(col)]
            choices=exact or [i for i,h in enumerate(headers) if i not in used and aliases(h)&aliases(col)]
            if len(choices)==1:
                i=choices[0];mapping[col]=i;used.add(i)
                if (exact and fullfreq[norm(col)]==1) or freq[norm(str(col).split('|')[-1])]==1:score+=1
        candidates.append((score,name,mapping))
    candidates.sort(key=lambda x:x[0],reverse=True)
    top=candidates[0]
    if top[0]<2 or (len(candidates)>1 and candidates[1][0]==top[0]):return 0,None,{}
    return top

def parse_table(raw,label):
    if raw.empty:raise ValueError('Empty file or worksheet: '+label)
    from .sococa_import import parse_sococa
    adapted=parse_sococa(raw,label)
    if adapted is not None:return adapted
    best=None
    for start in range(min(5,len(raw))):
        for depth in [1,2]:
            if start+depth>len(raw):continue
            headers=[]
            for i in range(raw.shape[1]):
                values=[str(raw.iloc[j,i]).strip() for j in range(start,start+depth) if pd.notna(raw.iloc[j,i])]
                headers.append(' | '.join(dict.fromkeys(values)))
            score,name,mapping=match(headers)
            if best is None or score>best[0]:best=(score,name,mapping,headers,start+depth)
    score,name,mapping,headers,offset=best
    if not name:
        headers=[str(v) if pd.notna(v) else 'Column '+str(i+1) for i,v in enumerate(raw.iloc[0])];offset=1
    # Keep all source rows after the detected header and all extra source fields.
    data=raw.iloc[offset:].reset_index(drop=True)
    if name:
        cols=schemas()[name]
        f=pd.DataFrame({c:data.iloc[:,mapping[c]] if c in mapping else pd.Series([None]*len(data)) for c in cols})
        used=set(mapping.values())
    else:
        f=pd.DataFrame(index=data.index);used=set();name='Uploaded: '+label
    for i,h in enumerate(headers):
        if i not in used:
            col=h or 'Column '+str(i+1)
            while col in f:col+=' (source)'
            f[col]=data.iloc[:,i]
    if name=='Response Clusters':validate_response(f)
    if name=='Main Spot' and len(f)!=1:raise ValueError('Main Spot must contain one event: '+label)
    f['_region']=f['Region'].fillna('Not specified').astype(str) if 'Region' in f else 'Not specified'
    from .geography import normalized
    f=normalized(f)
    f['_municipality']=f['_geo_city'].replace('', 'Not reported')
    return name,f

def read_file(name,payload):
    if name.lower().endswith('.csv'):
        raw=None
        for encoding in ['utf-8-sig','utf-16','cp1252']:
            try:raw=pd.read_csv(BytesIO(payload),header=None,encoding=encoding,sep=None,engine='python',skip_blank_lines=False);break
            except UnicodeError:continue
        if raw is None:raise ValueError('Unable to decode '+name)
        return [(name,*parse_table(raw,name))]
    book=pd.ExcelFile(BytesIO(payload))
    return [(name+' / '+sheet,*parse_table(pd.read_excel(book,sheet_name=sheet,header=None),name+' / '+sheet)) for sheet in book.sheet_names if sheet!='_pict']

def prepare_batch(files):
    grouped={};summary=[];errors=[]
    for name,payload in files:
        try:
            for source,section,frame in read_file(name,payload):
                grouped.setdefault(section,[]).append(frame)
                summary.append({'File / worksheet':source,'Detected section':section,'Rows':len(frame),'Status':'Preserved source table' if section.startswith('Uploaded:') else 'Matched'})
        except Exception as exc:errors.append(name+': '+str(exc))
    result={k:pd.concat(v,ignore_index=True) for k,v in grouped.items()}
    if 'Main Spot' in result and len(result['Main Spot'])!=1:errors.append('Multiple Main Spot rows found. A SitRep must contain one event.')
    if 'Response Clusters' in result:
        try:validate_response(result['Response Clusters'])
        except ValueError as exc:errors.append(str(exc))
    return result,summary,errors
