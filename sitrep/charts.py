import pandas as pd
import streamlit as st
from html import escape
COLORS=['#007eaf','#56b4dd','#96d2eb','#286a94','#a4bfd0','#d4e8f2']
def palette(values):
 colors={'Restored':'#00ad85','Not restored':'#f05a71','Partial service':'#f7b64c','Not specified':'#96a6b8','Subsided':'#00ad85','Class suspension':'#007eaf','Work suspension':'#ff9b16','Inside ECs':'#168bff','Outside ECs':'#ffad42','Inside ECs NOW':'#168bff','Outside ECs NOW':'#ffad42','Totally':'#f05a71','Partially':'#f7b64c','Validated Injured':'#168bff','For Validation':'#f7b64c','Not passable':'#f05a71','Passable with caution':'#f7b64c','Operational':'#00ad85','Non-operational':'#f05a71','Flooded':'#f05a71','Subsiding':'#00ad85','Passable to all vehicles':'#00ad85','Passable to light vehicles':'#f7b64c'}
 return [next((color for key,color in colors.items() if key.casefold()==str(v).strip().casefold()),COLORS[i%len(COLORS)]) for i,v in enumerate(values)]
def bars(frame,label,value,title,series=None,stacked=False,compact=False,dense=False,hide_zero=False):
 if title:st.subheader(title)
 if frame.empty:st.info('No records for this selection.');return
 frame=frame.copy();frame[value]=pd.to_numeric(frame[value],errors='coerce').fillna(0)
 if series:frame[series]=frame[series].replace({'Totally':'Totally Damaged','Partially':'Partially Damaged'})
 labels=list(frame.groupby(label,sort=False)[value].sum().sort_values(ascending=False,kind='stable').index)
 categories=list(frame[series].dropna().unique()) if series else []
 mapped=[{'Totally Damaged':'Totally','Partially Damaged':'Partially'}.get(v,v) for v in categories]
 colors=dict(zip(categories,palette(mapped)))
 grouped=frame.groupby([label,series] if series else label,sort=False)[value].sum()
 peak=float(frame.groupby(label,sort=False)[value].sum().max()) if stacked else float(grouped.max())
 peak=max(peak,1)
 rows=[]
 for name in labels:
  part=frame.loc[frame[label].eq(name)]
  tracks=[]
  if stacked and series:
   pieces=[]
   for category in categories:
    amount=float(part.loc[part[series].eq(category),value].sum());width=min(100,max(0,amount/peak*100))
    pieces.append(f'<span style="width:{width:.3f}%;background:{colors[category]}" title="{escape(str(category))}: {amount:,.0f}"></span>')
   tracks.append('<div class="sr-stack">'+''.join(pieces)+'</div>')
  else:
   for category in categories if series else [None]:
    amount=float(part.loc[part[series].eq(category),value].sum()) if series else float(part[value].sum())
    if hide_zero and amount==0:continue
    width=min(100,max(0,amount/peak*100));color=colors[category] if series else palette([name])[0] if label=='Status' else '#007eaf'
    tip=escape(f'{name} — {category or value}: {amount:,.0f}')
    tracks.append(f'<div class="sr-barline" title="{tip}"><div class="sr-track"><span style="width:{width:.3f}%;background:{color}"></span></div><b>{amount:,.0f}</b></div>')
  rows.append('<div class="sr-row"><div class="sr-place">'+escape(str(name))+'</div><div class="sr-series">'+''.join(tracks)+'</div></div>')
 legend=''.join(f'<span><i style="background:{colors[c]}"></i>{escape(str(c))}</span>' for c in categories)
 css='<style>.sr-chart.sr-dense{padding:4px 6px 2px}.sr-dense .sr-row{margin-bottom:6px}.sr-dense .sr-series{gap:2px}.sr-dense .sr-barline{min-height:14px}.sr-dense .sr-legend{margin:0 0 9px;font-size:13px}.sr-chart.sr-compact{padding:6px 6px 8px;margin-bottom:0}.sr-compact .sr-row{margin-bottom:9px}.sr-compact .sr-legend{margin-top:5px;padding-bottom:0}.sr-chart{background:transparent;padding:10px 8px 18px;width:100%;max-width:100%;box-sizing:border-box;margin-bottom:10px;display:flow-root;overflow:hidden}.sr-row{display:grid;grid-template-columns:minmax(50px,24%) minmax(0,1fr);gap:9px;align-items:center;margin-bottom:13px}.sr-place{color:#657d98;font-size:13px;line-height:1.4;overflow-wrap:anywhere}.sr-series{display:flex;flex-direction:column;gap:5px;min-width:0}.sr-barline{display:grid;grid-template-columns:minmax(0,1fr) 88px;align-items:center;gap:8px;min-height:16px;width:100%;min-width:0}.sr-track{min-width:0;width:100%;height:10px;overflow:hidden}.sr-track>span{display:block;height:100%;border-radius:0 2px 2px 0}.sr-barline b{width:88px;text-align:right;font-variant-numeric:tabular-nums;font-size:13px;font-weight:600;color:#254262;line-height:16px}.sr-legend{display:flex;flex-wrap:wrap;gap:7px 14px;margin:10px 0 0 0;padding-bottom:4px;font-size:13px;color:#657d98}.sr-legend>span{display:flex;align-items:center;gap:5px}.sr-legend i{display:inline-block;width:8px;height:8px;border-radius:50%}.sr-stack{display:flex;height:15px;width:100%}.sr-stack>span{height:100%;display:block}</style>'
 legend_html=('<div class="sr-legend">'+legend+'</div>') if legend else ''
 st.markdown(css+'<div class="sr-chart'+(' sr-compact' if compact else '')+(' sr-dense' if dense else '')+'">'+(legend_html if dense else '')+''.join(rows)+('' if dense else legend_html)+'</div>',unsafe_allow_html=True)
def donut(frame,label,value,title):
 if title:st.subheader(title)
 if frame.empty:st.info('No records for this selection.');return
 frame=frame.copy();frame[value]=pd.to_numeric(frame[value],errors='coerce')
 total=frame[value].sum()
 if total==0:st.info('No reported counts for this selection.');return
 domain=list(frame[label].unique());frame['Share']=frame[value]/total
 st.vega_lite_chart(frame,{'height':192,'layer':[{'mark':{'type':'arc','innerRadius':55,'outerRadius':83,'cornerRadius':3,'stroke':'white','strokeWidth':3},'encoding':{'theta':{'field':value,'type':'quantitative'},'color':{'field':label,'type':'nominal','scale':{'domain':domain,'range':palette(domain)},'legend':{'orient':'right','title':None,'labelLimit':160,'symbolType':'circle'}},'tooltip':[{'field':label},{'field':value,'format':',.0f'},{'field':'Share','format':'.1%'}]}},{'mark':{'type':'text','fontSize':25,'fontWeight':700,'color':'#102d50','dy':-5},'encoding':{'text':{'value':f'{total:,.0f}'}}},{'mark':{'type':'text','fontSize':10,'color':'#73849b','dy':17},'encoding':{'text':{'value':'TOTAL REPORTED'}}}],'config':{'background':'white','view':{'stroke':None},'legend':{'labelColor':'#60748f','labelFontSize':11}}},width='stretch')
def source(d,name):
 from .data import records
 from .ui import table
 with st.expander(name.strip()+' — source records'):table(records(d,name))
def by_area(d,name,cols):
 f=d[name];out=pd.DataFrame({'Municipality':f['_municipality']})
 for label,index in cols.items():out[label]=pd.to_numeric(f.iloc[:,index],errors='coerce').values
 return out
