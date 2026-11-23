"""Derived metrics from the uploaded section tables, with explicit units."""
import pandas as pd


def parse_date(v):
    if pd.isna(v):return pd.NaT
    for fmt in ['%Y-%m-%d','%m-%d-%Y','%m/%d/%Y','%m/%d/%y','%d %b %Y']:
        try:return pd.to_datetime(str(v).strip(),format=fmt)
        except (ValueError,TypeError):pass
    return pd.to_datetime(v,errors='coerce')

def derive(book):
    rows=[]
    def frame(name):return book.get(name,pd.DataFrame())
    def add(category,metric,value,unit,source,calculation,count):
        rows.append(dict(category=category,metric=metric,value=value,unit=unit,source=source,calculation=calculation,rows=count))
    def measure(category,sheet,index,label,unit):
        f=frame(sheet)
        if f.empty:return
        values=pd.to_numeric(f.iloc[:,index].astype('string').str.replace(',','',regex=False),errors='coerce').dropna()
        if not values.empty:add(category,label,values.sum(),unit,sheet+' / '+str(f.columns[index]),' + '.join(str(v) for v in values)+' = '+str(values.sum()),len(values))
    def count(category,sheet,label):
        f=frame(sheet)
        if not f.empty:add(category,label,len(f),'records',sheet,'Count of uploaded source rows',len(f))
    def statuses(category,sheet,index):
        f=frame(sheet)
        if f.empty:return
        for status,n in f.iloc[:,index].fillna('Not specified').astype(str).str.strip().value_counts().items():
            add(category,sheet+': '+status,int(n),'records',sheet+' / '+str(f.columns[index]),'Count of records with this recorded status',int(n))
    for index,label,unit in [(4,'Affected barangays','barangays'),(5,'Affected families','families'),(6,'Affected persons','persons'),(14,'Families outside ECs (NOW)','families'),(16,'Persons outside ECs (NOW)','persons')]:
        measure('Population and Housing','Affected population',index,label,unit)
    for index,label in [(4,'Totally damaged houses'),(5,'Partially damaged houses')]:measure('Population and Housing','Damage Houses ',index,label,'houses')
    for index,label in [(4,'Validated deaths'),(5,'Validated injured'),(6,'Validated missing'),(7,'Deaths for validation'),(8,'Injured for validation'),(9,'Missing for validation')]:measure('Health','Cassualties version 2',index,label,'persons')
    measure('Infrastructure and Services','Damage to Infrastructure',7,'Damaged infrastructure','assets')
    measure('Infrastructure and Services','Damage to Infrastructure',11,'Infrastructure damage cost','PHP')
    measure('Infrastructure and Services','Damage Houses ',6,'Reported housing damage amount','PHP')
    measure('Infrastructure and Services','Other Damages Assets',8,'Other damaged assets cost','PHP')
    for sheet,col in [('Power',8),('Water Supply',7)]:
        count('Infrastructure and Services',sheet,sheet+' interruption records')
        f=frame(sheet)
        if not f.empty:
            n=f.iloc[:,col].map(parse_date).notna().sum()
            add('Infrastructure and Services',sheet+' records with a restoration date',int(n),'records',sheet+' / '+str(f.columns[col]),'Count of nonblank restoration dates; historical record, not live service status',len(f))
    for sheet,index in [('Roads and Bridges',7),('Status of Airports',5),('Status Seaports',5)]:
        statuses('Logistics',sheet,index)
    for sheet in ['Status of Airports','Status Seaports']:
        measure('Logistics',sheet,6,sheet+': reported stranded passengers','persons')
    statuses('Emergency Telecommunications','Communication Lines',5)
    for index in [10,11,13,14,16,17]:
        measure('Emergency Telecommunications','Communication Lines',index,str(frame('Communication Lines').columns[index]).split('|')[-1].strip() if not frame('Communication Lines').empty else '', 'sites')
    statuses('Related Incidents','Related Incidents',4)
    for sheet,category,start,end in [('Class Suspension','Education',6,8),('Work Suspension','Work Suspension',5,7)]:
        f=frame(sheet)
        if f.empty:continue
        count(category,sheet,'Reported '+sheet.lower()+' entries')
        days=[];details=[];incomplete=0
        for _,r in f.iterrows():
            a=parse_date(r.iloc[start]);b=parse_date(r.iloc[end])
            if pd.isna(a) or pd.isna(b) or b<a:incomplete+=1;continue
            value=(b.normalize()-a.normalize()).days;days.append(value)
            details.append(f'{a:%d %b %Y} to {b:%d %b %Y}: {value} '+('day' if value==1 else 'days'))
        if days:
            add(category,sheet+' duration (resumption date excluded)' if len(days)==1 else sheet+' record-days (sum across completed records)',sum(days),'days' if len(days)==1 else 'record-days',sheet+' / suspension date and resumption date','; '.join(details),len(days))
        if incomplete:add(category,'Duration not calculable: missing or reversed dates',incomplete,'records',sheet,'Dates missing or end precedes start; no duration assumed',incomplete)
    return rows
