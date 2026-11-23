"""Vector icons and compact, portrait response summary."""
from html import escape
from reportlab.lib import colors
from reportlab.graphics.shapes import Drawing, Rect, Line, Polygon, Circle
from reportlab.platypus import Paragraph, Table, TableStyle, PageBreak, Spacer, KeepTogether
from reportlab.lib.styles import ParagraphStyle
from .response_summary import CATEGORIES, totals, display_value


def icon(category):
    d=Drawing(30,30);blue=colors.HexColor('#218ad0');white=colors.white
    d.add(Rect(1,1,28,28,rx=5,fillColor=blue,strokeColor=None))
    def line(x,y,a,b):d.add(Line(x,y,a,b,strokeColor=white,strokeWidth=1.8))
    if category=='Health':
        d.add(Rect(12,6,6,18,fillColor=white,strokeColor=None));d.add(Rect(6,12,18,6,fillColor=white,strokeColor=None))
    elif category in ('Camp Management','Education'):
        d.add(Polygon([5,16,15,25,25,16],fillColor=None,strokeColor=white,strokeWidth=1.8))
        d.add(Rect(8,6,14,11,fillColor=None,strokeColor=white,strokeWidth=1.5));line(14,6,14,13);line(18,6,18,13)
    elif category=='Logistics':
        d.add(Rect(5,12,13,10,fillColor=None,strokeColor=white));d.add(Rect(18,12,7,7,fillColor=None,strokeColor=white))
        for x in [9,22]:d.add(Circle(x,9,3,fillColor=white,strokeColor=None))
    elif category=='Emergency Telecommunications':
        line(15,6,15,22);line(9,6,15,22);line(21,6,15,22)
        for x in [7,23]:d.add(Circle(x,23,2,fillColor=white,strokeColor=None))
    elif category=='Law and Order':
        d.add(Polygon([7,23,15,26,23,23,22,12,15,5,8,12],fillColor=None,strokeColor=white,strokeWidth=2))
    elif category=='Search, Rescue and Retrieval':
        d.add(Circle(13,18,7,fillColor=None,strokeColor=white,strokeWidth=2));line(18,13,25,6)
    else:
        d.add(Rect(6,7,18,16,fillColor=None,strokeColor=white,strokeWidth=1.7));line(6,17,24,17);line(15,7,15,23)
    return d


def metric_label(category, metric):
    prefix = category + ': '
    if metric.casefold().startswith(prefix.casefold()):
        return metric[len(prefix):]
    if metric.casefold().startswith('reported ') and metric.endswith(' entries'):
        return 'Reported entries'
    if metric in ('Class Suspension duration (resumption date excluded)',
                  'Work Suspension duration (resumption date excluded)'):
        return 'Duration'
    return metric


def response_pages(book,event,timestamp_suffix,width):
    rows=totals(book)
    normal=ParagraphStyle('ResponseNormal',fontName='SitRep',fontSize=7.5,leading=10,textColor=colors.HexColor('#273649'))
    title=ParagraphStyle('ResponseTitle',parent=normal,fontName='SitRepBold',fontSize=9,leading=12)
    label=ParagraphStyle('ResponseLabel',parent=normal,fontSize=7,leading=9)
    blue=ParagraphStyle('ResponseValue',parent=normal,fontName='SitRepBold',textColor=colors.HexColor('#246fb9'),fontSize=11,leading=14)
    p=lambda x,style=normal:Paragraph(escape(str(x)),style)
    cluster_rows=[r for r in rows if r['source']=='Response Clusters']
    if cluster_rows:
        from .response_summary import validate_response
        import pandas as pd
        snapshot=validate_response(book['Response Clusters'])['As of'].iloc[0]
        date=pd.Timestamp(snapshot).strftime('%d %B %Y, %I:%M %p')
        story=[PageBreak(),p('NDRRMC Response Clusters Essential Elements of Information | '+event,title),
               Spacer(1,4),p('As of '+date),Spacer(1,12)]
        groups=[(category,[r for r in cluster_rows if r['category']==category])
                for category in CATEGORIES if any(r['category']==category for r in cluster_rows)]
        impact=[r for r in rows if r['source']!='Response Clusters']
        groups.append((None,[]))
        groups.extend((category,[r for r in impact if r['category']==category])
                      for category in CATEGORIES if any(r['category']==category for r in impact))
        if not impact:groups.pop()
    else:
        story=[PageBreak(),p('RESPONSE AND IMPACT SUMMARY | '+event+timestamp_suffix,title),Spacer(1,12)]
        groups=[(category,[r for r in rows if r['category']==category]) for category in CATEGORIES]
    gutter=32
    for category,metrics in groups:
        if category is None:
            story.extend([PageBreak(),p('RESPONSE AND IMPACT SUMMARY | '+event+timestamp_suffix,title),Spacer(1,12)])
            continue
        heading_label=('Camp Coordination and Camp Management (CCCM) and Internally Displaced Persons Protection (IDPP)' if cluster_rows and category=='Camp Management' else category)
        heading=Table([[icon(category),p(heading_label.upper(),title)]],colWidths=[gutter,width-gutter],hAlign='LEFT')
        heading.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),0),('TOPPADDING',(0,0),(-1,-1),0),('BOTTOMPADDING',(0,0),(-1,-1),1)]))
        if not metrics:
            story.append(KeepTogether([heading,Paragraph('Not reported',ParagraphStyle('ResponseMissing',parent=normal,leftIndent=gutter)),Spacer(1,6)]))
            continue
        columns=3 if len(metrics)>=3 else 2
        cell_width=(width-gutter)/columns
        for offset in range(0,len(metrics),columns):
            group=metrics[offset:offset+columns]
            cells=[[p(metric_label(category,r['metric']).upper(),label),p(display_value(r),blue)]+([p(r['remarks'])] if r.get('remarks') else []) for r in group]
            cells += ['']*(columns-len(cells))
            grid=Table([['']+cells],colWidths=[gutter]+[cell_width]*columns,hAlign='LEFT')
            grid.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),10),('TOPPADDING',(0,0),(-1,-1),2),('BOTTOMPADDING',(0,0),(-1,-1),3)]))
            story.append(KeepTogether([heading,grid]) if offset==0 else grid)
        story.append(Spacer(1,7))
    story.append(p('Counts labeled “records” refer to uploaded rows. Suspension durations exclude the resumption date. See Reports for sources and calculation details.'))
    return story
