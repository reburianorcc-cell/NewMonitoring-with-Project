from io import BytesIO
import pandas as pd

def load_workbook(source):
 book=pd.ExcelFile(source);result={}
 for name in book.sheet_names:
  raw=pd.read_excel(book,sheet_name=name,header=None)
  n=1 if name in ('Main Spot','Response Clusters') else 2;labels=[]
  for c in range(raw.shape[1]):
   top=str(raw.iloc[0,c]) if pd.notna(raw.iloc[0,c]) else ''
   sub=str(raw.iloc[1,c]) if n==2 and pd.notna(raw.iloc[1,c]) else ''
   labels.append(top+' | '+sub if sub and top else sub or top or f'Column {c+1}')
  f=raw.iloc[n:].copy();f.columns=labels
  keep=[c for c in f.columns if not c.startswith('Column ') and c!='Extraction note']
  f=f[keep].dropna(how='all').reset_index(drop=True)
  if 'SpotName' in f:f=f.loc[f.SpotName.notna()].copy()
  f['_region']=f['Region'].fillna('Not specified').astype(str) if 'Region' in f else 'Not specified'
  # Population and housing are regional totals. Consistent regional charts
  # avoid mixing province, municipality and regional subtotals.
  from .geography import normalized
  f=normalized(f)
  f['_municipality']=f['_geo_city'].replace('', 'Not reported')
  result[name]=f
 for required in ['Main Spot','Affected population','Damage to Infrastructure']:
  if required not in result:raise ValueError('Missing worksheet: '+required)
 return result

def num(d,sheet,col):
 f=d.get(sheet,pd.DataFrame())
 if f.empty or len(f.columns)<=col:return 0
 return pd.to_numeric(f.iloc[:,col].astype(str).str.replace(',','',regex=False),errors='coerce').sum()

def records(d,name):
 return d.get(name,pd.DataFrame()).loc[:,lambda frame:~frame.columns.astype(str).str.startswith('_')].copy()
