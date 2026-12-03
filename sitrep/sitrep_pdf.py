"""Portrait SitRep: reference-style summaries and full-width annex tables.

Only uploaded workbook records supply report data. The reference letterhead is
an included design asset, not a runtime PDF or a source of numeric report data.
"""
from io import BytesIO
from pathlib import Path
from datetime import date, datetime
from html import escape
import re
import numbers
import pandas as pd
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from .data import num

ASSETS=Path(__file__).parent/'assets'
WIDTH=A4[0]-44
YELLOW=colors.HexColor('#e8f2fc')
GREEN=colors.HexColor('#dcecfb')
PINK=colors.HexColor('#edf2f8')


def fmt(v,missing='-'):
    if v is None or pd.isna(v) or str(v).strip()=='':return missing
    if isinstance(v,(datetime,date,pd.Timestamp)):
        return v.strftime('%d %b %Y')
    if isinstance(v,numbers.Real):
        return f'{v:,.0f}' if float(v).is_integer() else f'{v:,.2f}'
    return str(v).replace('\u2011','-')


def _fonts():
    if 'SitRep' not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont('SitRep',str(ASSETS/'DejaVuSans.ttf')))
        pdfmetrics.registerFont(TTFont('SitRepBold',str(ASSETS/'DejaVuSans-Bold.ttf')))


def _p(value,size=6.2,bold=False,align=0):
    return Paragraph(escape(fmt(value)).replace('\n','<br/>'),ParagraphStyle(
        'cell',fontName='SitRepBold' if bold else 'SitRep',fontSize=size,
        leading=size*1.3,alignment=align,splitLongWords=True,spaceAfter=0))


def _table(head,rows,weights=None,spans=(),font=6.2,groups=()):
    """Every column fits inside WIDTH; only vertical pagination is allowed."""
    count=len(head[0]);weights=weights or [1]*count
    widths=[WIDTH*w/sum(weights) for w in weights]
    cells=[[_p(v,font,True,1) for v in row] for row in head]
    cells += [[_p(v,font) for v in row] for row in rows]
    table=Table(cells,colWidths=widths,repeatRows=len(head),hAlign='CENTER',splitByRow=1,splitInRow=0)
    commands=[('GRID',(0,0),(-1,-1),.25,colors.HexColor('#cbd8e6')),('VALIGN',(0,0),(-1,-1),'TOP'),
              ('LEFTPADDING',(0,0),(-1,-1),3),('RIGHTPADDING',(0,0),(-1,-1),3),
              ('TOPPADDING',(0,0),(-1,-1),3),('BOTTOMPADDING',(0,0),(-1,-1),3)]
    commands += [('BACKGROUND',(0,0),(-1,len(head)-1),colors.HexColor('#e7eff9')),('LINEBELOW',(0,len(head)-1),(-1,len(head)-1),.8,colors.HexColor('#288cce')),('ROWBACKGROUNDS',(0,len(head)),(-1,-1),[colors.white,colors.HexColor('#f7fafd')])]
    commands += [('SPAN',a,b) for a,b in spans]
    for index,color in groups:commands.append(('BACKGROUND',(0,len(head)+index),(-1,len(head)+index),color))
    table.setStyle(TableStyle(commands))
    return table


def _sum(frame,index):
    return pd.to_numeric(frame.iloc[:,index],errors='coerce').sum(min_count=1) if not frame.empty else float('nan')


def _regional(frame):
    return frame.groupby('_municipality' if frame.attrs.get('geographic_label') else '_region',sort=False) if not frame.empty else []


def _numeric_rows(frame,indices):
    rows=[]
    if frame.empty:return rows
    rows.append(['TOTAL']+[_sum(frame,i) for i in indices])
    for region,f in _regional(frame):rows.append([region]+[_sum(f,i) for i in indices])
    return rows


def _status(v):
    s=re.sub('[^a-z]','',str(v).lower())
    return {'operational':'Operational','nonoperational':'Non-operational'}.get(s,'Not reported')


def generate_sitrep(d,report_no=None,scope='All Regions',narrative='',include_annexes=True,heading=None,update_timestamp=None):
    _fonts();out=BytesIO();story=[]
    area_label=next((f.attrs.get('geographic_label') for f in d.values() if f.attrs.get('geographic_label')),'Region')
    main=d['Main Spot'];mainrow=main.iloc[0] if not main.empty else None
    event=str(mainrow.iloc[2]) if mainrow is not None else 'Event not reported'
    event=event.replace('Tropical Cyclone ','TC ')
    number=str(report_no if report_no is not None else mainrow.iloc[3] if mainrow is not None else '-')
    updated=pd.to_datetime(mainrow.iloc[5],errors='coerce') if mainrow is not None else pd.NaT
    if update_timestamp is not None:
        updated=pd.Timestamp(update_timestamp)
    asof=updated.strftime('%B %d, %Y %I:%M %p') if pd.notna(updated) else 'Date not reported'
    incidents_heading='RELATED INCIDENTS'
    timestamp_suffix=updated.strftime(' as of (%B %d, %Y %H:%M)') if pd.notna(updated) else ''
    incidents_heading+=timestamp_suffix
    def text(value,size=7,center=False):story.append(_p(value,size,align=1 if center else 0));story.append(Spacer(1,5))
    def band(title):
        story.append(Spacer(1,12))
        t=Table([[_p(title,8.2,True,0)]],colWidths=[WIDTH]);t.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,-1),YELLOW),('LINEBEFORE',(0,0),(0,0),3,colors.HexColor('#2086cf')),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
        t.keepWithNext=True;story.append(t);story.append(Spacer(1,6))
    def add(head,rows,weights=None,spans=(),font=6.2,groups=()):
        if not rows:text('Not reported in the uploaded workbook for this selection.',6.5,True)
        else:story.append(_table(head,rows,weights,spans,font,groups));story.append(Spacer(1,7))
    doc=SimpleDocTemplate(out,pagesize=A4,leftMargin=22,rightMargin=22,topMargin=23,bottomMargin=29,
                          title=f'SitRep No. {number} for {event}',author='SOCOCA')
    # Main Spot is used once here as the event heading, never repeated as an annex.
    from .report_heading import heading_flowables
    story.extend(heading_flowables(heading or {},WIDTH))
    story.append(Spacer(1,12))
    story.append(_p('Situational Report for '+event,12,True,1));story.append(Spacer(1,9))
    story.append(_p(f'SitRep No. {number} for {event}',10,True,1));story.append(Spacer(1,9))
    if pd.notna(updated):
        story.append(_p(asof,8,False,1));story.append(Spacer(1,10))
    if narrative.strip():
        for block in narrative.strip().split('\n\n'):text(block,8)
    else:
        text('SITUATION OVERVIEW',8)
        text('Event chronology and landfall information are not supplied in the uploaded workbook. Add verified narrative in Reports before generating this section.',8)
    text('Report coverage: '+scope,7)
    pop=d['Affected population']
    if not pop.empty:
        text(f'A total of {num(d,"Affected population",5):,.0f} families or {num(d,"Affected population",6):,.0f} persons were affected in {num(d,"Affected population",4):,.0f} barangays.',8)
    story.append(Spacer(1,8))
    band(incidents_heading)
    inc=d['Related Incidents'];incident_rows=[]
    def incident_counts(f):
        kinds=f.iloc[:,4].fillna('').astype(str).str.lower();statuses=f.iloc[:,10].fillna('').astype(str).str.lower()
        flood=kinds.str.contains('flood')
        return [int(kinds.str.contains('river swelling').sum()),int((flood&statuses.eq('flooded')).sum()),int((flood&statuses.eq('subsided')).sum()),int((flood&statuses.eq('receding')).sum()),int(kinds.str.contains('tornado|strong winds|destructive',regex=True).sum()),int(kinds.str.contains('tree').sum()),int(kinds.str.contains('landslide').sum())]
    if not inc.empty:
        incident_rows=[['TOTAL']+incident_counts(inc)]+[[region]+incident_counts(f) for region,f in _regional(inc)]
    text('Reported incidents by region. Flood status is the status recorded at the report date.',6,True)
    h=[[area_label.upper(),'River swelling','Flooded areas','','','Tornado / strong winds','Uprooted / fallen tree','Rain-induced landslide'],['','','Flooded','Subsided','Receding','','','']]
    add(h,incident_rows,[1.3,1,1,1,1,1.1,1.1,1.1],spans=[((0,0),(0,1)),((1,0),(1,1)),((2,0),(4,0)),((5,0),(5,1)),((6,0),(6,1)),((7,0),(7,1))],font=5.8)
    band('AFFECTED POPULATION')
    if not pop.empty:text(f'A total of {num(d,"Affected population",5):,.0f} families or {num(d,"Affected population",6):,.0f} persons were affected. Of these, {num(d,"Affected population",10):,.0f} families or {num(d,"Affected population",12):,.0f} persons were inside {num(d,"Affected population",8):,.0f} ECs and {num(d,"Affected population",14):,.0f} families or {num(d,"Affected population",16):,.0f} persons were outside ECs.',6.2,True)
    add([[area_label.upper(),'AFFECTED','','','INSIDE ECs','','','OUTSIDE ECs',''],['','Brgy.','Families','Persons','No. ECs','Families','Persons','Families','Persons']],_numeric_rows(pop,[4,5,6,8,10,12,14,16]),[1.5,.65,1,1.1,.65,.85,1,.85,1],spans=[((0,0),(0,1)),((1,0),(3,0)),((4,0),(6,0)),((7,0),(8,0))],font=5.7)
    band('CASUALTIES');cas=d['Cassualties version 2'];rows=[]
    if not cas.empty:
        for region,f in [('TOTAL',cas)]+list(_regional(cas)):
            vals=[_sum(f,i) for i in range(4,10)];rows.append([region]+vals+[vals[i]+vals[i+3] for i in range(3)])
    add([[area_label.upper(),'VALIDATED','','','FOR VALIDATION','','','TOTAL REPORTED','',''],['','Dead','Injured','Missing','Dead','Injured','Missing','Dead','Injured','Missing']],rows,[1.5]+[1]*9,spans=[((0,0),(0,1)),((1,0),(3,0)),((4,0),(6,0)),((7,0),(9,0))],font=5.7)
    band('ROADS AND BRIDGES');roads=d['Roads and Bridges'];rows=[]
    if not roads.empty:
        for region,f in [('TOTAL',roads)]+list(_regional(roads)):
            types=f.iloc[:,4].fillna('').astype(str).str.lower();statuses=f.iloc[:,7].fillna('').astype(str).str.upper()
            bridge=types.str.contains('bridge');np=statuses.str.contains('NPATV');lv=statuses.str.contains('PTLV');allv=statuses.str.contains('PATV')&~np
            rows.append([region,int((~bridge&np).sum()),int((bridge&np).sum()),int((~bridge&allv).sum()),int((bridge&allv).sum()),int(lv.sum())])
    add([[area_label.upper(),'NOT PASSABLE','','PASSABLE - ALL VEHICLES','','LIGHT VEHICLES'],['','Roads','Bridges','Roads','Bridges','Roads / bridges']],rows,[1.6,1,1,1,1,1.3],spans=[((0,0),(0,1)),((1,0),(2,0)),((3,0),(4,0)),((5,0),(5,1))],font=5.9)
    story.append(PageBreak())
    # Service summaries preserve the unit of the Excel rows (provider / outage records).
    for name,title in [('Power','POWER'),('Water Supply','WATER SUPPLY'),('Communication Lines','COMMUNICATION LINES'),('Status of Airports','STATUS OF AIRPORTS'),('Status Seaports','STATUS OF SEAPORTS')]:
        band(title);f=d[name];rows=[]
        utility=name in ['Power','Water Supply']
        labels=['Restoration not reported','Restoration date recorded'] if utility else ['Non-operational','Operational','Not reported']
        text('Counts are reported records, which may include multiple records for one municipality.' if utility or name=='Communication Lines' else 'Status of reported facilities at the snapshot date.',6,True)
        if not f.empty:
            for region,part in [('TOTAL',f)]+list(_regional(f)):
                if utility:
                    restored=pd.to_datetime(part.iloc[:,8 if name=='Power' else 7],errors='coerce').notna()
                    row=[region,int((~restored).sum()),int(restored.sum())]
                else:
                    counts=part.iloc[:,5].map(_status).value_counts();row=[region]+[int(counts.get(label,0)) for label in labels]
                rows.append(row)
        add([[area_label.upper()]+labels],rows,[1.4]+[1]*len(labels),font=6.3)
        if utility:text('Restoration dates are shown as recorded; absence of a restoration date is not proof of an ongoing outage. Source date anomalies are retained.',5.8,True)
    story.append(Spacer(1,8))
    band('DAMAGED HOUSES')
    add([[area_label.upper(),'NO. OF DAMAGED HOUSES','','','AMOUNT (PHP)'],['','Totally','Partially','Total','']],[[r[0],r[1],r[2],r[1]+r[2],r[3]] for r in _numeric_rows(d['Damage Houses '],[4,5,6])],[1.4,1,1,1,1.3],spans=[((0,0),(0,1)),((1,0),(3,0)),((4,0),(4,1))])
    band('DAMAGE TO INFRASTRUCTURE')
    add([[area_label.upper(),'NUMBER OF DAMAGED INFRASTRUCTURE','COST OF DAMAGE (PHP)']],_numeric_rows(d['Damage to Infrastructure'],[7,11]),[1.2,1.5,1.5])
    from .impact_summary import derive
    for name,title in [('Class Suspension','CLASS SUSPENSION'),('Work Suspension','WORK SUSPENSION')]:
        band(title);f=d[name];rows=[]
        if not f.empty:
            for region,part in [('TOTAL',f)]+list(_regional(f)):
                duration=next((m for m in derive({name:part}) if m['unit'] in ('days','record-days')),None)
                rows.append([region,len(part),duration['rows'] if duration else 0,duration['value'] if duration else None])
        text('Days exclude the resumption date. Totals sum completed records; overlapping records are not unique calendar days.',6,True)
        add([[area_label.upper(),'SUSPENSION RECORDS','RECORDS WITH VALID DATES','SUSPENSION RECORD-DAYS']],rows,[1.1,1,1.1,1.1])
    band('RESOURCES AND ASSISTANCE')
    text('Resource stock, required quantities, delivery quantities and shortages: not supplied in the uploaded workbook.',6.5,True)
    from .response_pdf import response_pages
    story.extend(response_pages(d,event,timestamp_suffix,WIDTH))
    # Source-like, full-width annex tables. No metadata ID tables or horizontal splits.
    if include_annexes:
        plans=[
            ('Related Incidents',incidents_heading,[('Municipality',1.05),('Barangay',.95),(4,1),(5,.8),(6,.55),(7,2),(8,1.25),(9,1.35),(10,.75)]),
            ('Affected population','AFFECTED POPULATION',[('Region',1.3)]+[(i,1) for i in range(4,17)]),
            ('Cassualties version 2','CASUALTIES',[('Region',1.5)]+[(i,1) for i in range(4,10)]),
            ('Roads and Bridges','ROADS AND BRIDGES',[('Municipality',1.1),('Barangay',.8),(4,.7),(5,.9),(6,1.9),(7,1.1),(8,.8),(9,.6),(10,.8),(11,.6)]),
            ('Power','POWER',[('Municipality',1.1),('Barangay',1.1),(4,.65),(5,.9),(6,.9),(7,.6),(8,.9),(9,2)]),
            ('Water Supply','WATER SUPPLY',[('Municipality',1),('Barangay',1),(4,.6),(5,.8),(6,1),(7,1),(8,2)]),
            ('Communication Lines','COMMUNICATION LINES',[('Municipality',1),('Barangay',.8),(4,.8),(5,1),(6,.9),(7,.6),(8,.9),(9,.6)]),
            ('Status of Airports','STATUS OF AIRPORTS',[(4,1.4),(5,.8),(6,.6),(7,.9),(8,.6),(9,.9),(10,.6),(11,1.8)]),
            ('Status Seaports','STATUS OF SEAPORTS',[('Municipality',.9),('Barangay',.7),(4,1.2),(5,.9),(7,.85),(8,.55),(9,.85),(10,.55),(11,1.7)]),
            ('Damage Houses ','DAMAGED HOUSES',[('Region',1.4),(4,1),(5,1),(6,1.2)]),
            ('Damage to Infrastructure','DAMAGE TO INFRASTRUCTURE',[('Municipality',1),('Barangay',.8),(4,.9),(5,.7),(6,1.8),(7,.5),(8,.55),(9,.55),(10,.8),(11,.95),(12,1.5)]),
            ('Class Suspension','CLASS SUSPENSION',[('Municipality',1), (4,.7),(5,.7),(6,.9),(7,.6),(8,.9),(9,.6),(10,2)]),
            ('Work Suspension','WORK SUSPENSION',[('Municipality',1),(4,.8),(5,1),(6,.6),(7,1),(8,.6),(9,2)]),
            ('Other Damages Assets','OTHER DAMAGED ASSETS',[('Municipality',1)]+[(i,1) for i in range(4,10)])]
        short={'TIME OF SUSPENSION':'Time suspended','TIME RESUMED':'Time resumed','CLASSIFICATION':'Class.','Type of Incident':'Type of incident','Date of Occurrence: (date/month/year)':'Date of occurrence','Time of Occurrence:':'Time',
               'Status (for flooded areas only)':'Flood status','DATE OF SUSPENSION (MM/DD/YY)':'Date suspended','DATE RESUMED (MM/DD/YY)':'Date resumed',
               'RMARKS':'Remarks','Date of Interruption/Outage (date, Month year)':'Date interrupted','Date of Interruption (date, Month year)':'Date interrupted',
               'Date Restoration (date, Month year)':'Date restored','Date Restored (date, Month year)':'Date restored',
               'Date Reported (Passable), (date, Month year)':'Date passable','Date Reported (Not Passable), (date, Month year)':'Date not passable',
               'Time Reported (passable)':'Time passable','Time Reported (Not passable)':'Time not passable',
               'DATE REPORTED (Non-Operational) DD/MM/YY':'Date non-operational','TIME REPORTED (Non-Operational)':'Time',
               'DATE REPORTED (Operational) DD/MM/YY':'Date operational','TIME REPORTED (Operational)':'Time',
               'NO. OF DAMAGED HOUSES TOTALLY':'Totally damaged','NO. OF DAMAGED HOUSES PARTIALLY':'Partially damaged','NUMBER OF DAMAGED':'No. damaged'}
        story.append(PageBreak())
        for name,title,plan in plans:
            f=d[name];story.append(Spacer(1,8))
            heading=_p(title,8.5,True);heading.keepWithNext=True;story.append(heading);story.append(Spacer(1,6))
            if f.empty:text('Not reported for this selection.',7);continue
            columns=[f.columns[key] if isinstance(key,int) else key for key,w in plan]
            labels=[short.get(str(c).split(' | ',1)[-1],str(c).split(' | ',1)[-1]) for c in columns]
            weights=[w for key,w in plan]
            # Preserve top-level groups for repeated CUM/NOW or validation headers.
            heads=[labels];spans=[]
            if name=='Affected population':
                heads=[[area_label.upper(),'AFFECTED','','','NO. ECs','','INSIDE ECs','','','','OUTSIDE ECs','','',''],
                       ['','Brgy.','Families','Persons','CUM','NOW','Families CUM','Families NOW','Persons CUM','Persons NOW','Families CUM','Families NOW','Persons CUM','Persons NOW']]
                spans=[((0,0),(0,1)),((1,0),(3,0)),((4,0),(5,0)),((6,0),(9,0)),((10,0),(13,0))]
            elif name=='Cassualties version 2':
                heads=[[area_label.upper(),'VALIDATED','','','FOR VALIDATION','',''],['','Dead','Injured','Missing','Dead','Injured','Missing']]
                spans=[((0,0),(0,1)),((1,0),(3,0)),((4,0),(6,0))]
            rows=[];groups=[]
            if name not in ['Affected population','Cassualties version 2','Damage Houses ']:
                for region,region_frame in _regional(f):
                    groups.append((len(rows),GREEN));rows.append([str(region)]+['']*(len(columns)-1))
                    for province,part in region_frame.groupby('Province',sort=False,dropna=False):
                        if pd.notna(province):groups.append((len(rows),PINK));rows.append([str(province)]+['']*(len(columns)-1))
                        rows.extend(part[columns].values.tolist())
            else:rows=f[columns].values.tolist()
            size=5.3 if len(columns)>10 else 5.8 if len(columns)>8 else 6.2
            add(heads,rows,weights,spans,font=size,groups=groups)
        text('Workbook source references are retained in the Excel file. Photos and resource quantities not present in the workbook are not inferred.',6)
    if include_annexes:
        for name,f in d.items():
            if not name.startswith('Uploaded:'):continue
            story.append(PageBreak())
            text(name,9)
            original=f.loc[:,~f.columns.astype(str).str.startswith('_')]
            add([list(original.columns)],original.fillna('Not reported').values.tolist(),font=5.5)
    def footer(canvas,document):
        canvas.saveState();canvas.setFont('SitRep',5.5)
        canvas.setFillColor(colors.black);canvas.drawCentredString(A4[0]/2,15,f'Page {document.page}')
        canvas.drawString(22,15,'Workbook-generated SitRep | '+scope);canvas.restoreState()
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return out.getvalue()
