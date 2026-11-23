from html import escape
import numbers
import streamlit as st
CSS = """<style>
/* Keep the app powered by Streamlit while removing Streamlit's visible chrome. */
#MainMenu,
footer,
header[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
[data-testid="stAppDeployButton"],
[data-testid="manage-app-button"],
.stDeployButton {
  display: none !important;
  visibility: hidden !important;
}
[data-testid="stAppViewContainer"] > .main {
  padding-top: 0 !important;
}
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"],.stApp{font-family:Inter,Arial,sans-serif}.stApp{background:linear-gradient(125deg,#f7faff,#eef5fc)}
.block-container{max-width:1680px;padding:1.25rem 1.3rem 3rem} header[data-testid="stHeader"]{background:transparent}
h1,h2,h3{color:#09234b;letter-spacing:-.6px} h3{font-size:1.1rem!important;font-weight:800!important;padding-top:0!important} p{line-height:1.5}
[data-testid="stSidebar"] [class*="st-key-sitrep_nav_"]{width:calc(100% - 18px)!important;margin:.08rem 0 .08rem 18px!important;position:relative}
[data-testid="stSidebar"] [class*="st-key-sitrep_nav_"]::before{content:"";position:absolute;left:-10px;top:5px;bottom:5px;width:2px;border-radius:2px;background:#39a7ef44}
[data-testid="stSidebar"] [class*="st-key-sitrep_nav_"] .stButton{margin:0!important}
[data-testid="stSidebar"] [class*="st-key-sitrep_nav_"] button{height:40px!important;min-height:40px!important;padding:7px 12px!important;border-radius:9px!important;font-size:.9rem!important;display:flex!important;align-items:center!important;justify-content:flex-start!important;text-align:left!important;gap:.65rem!important}
[data-testid="stSidebar"] [class*="st-key-sitrep_nav_"] button>div,[data-testid="stSidebar"] [class*="st-key-sitrep_nav_"] button>span{display:flex!important;align-items:center!important;justify-content:flex-start!important;text-align:left!important;width:100%!important}
[data-testid="stSidebar"] [class*="st-key-sitrep_nav_"] button [data-testid="stMarkdownContainer"]{flex:1!important;text-align:left!important}
[data-testid="stSidebar"] [class*="st-key-sitrep_nav_"] button p{margin:0!important;text-align:left!important;width:100%!important}
[data-testid="stSidebar"] [class*="st-key-sitrep_nav_"] button [data-testid="stIconMaterial"]{width:21px!important;min-width:21px!important;max-width:21px!important;justify-content:center!important;flex:0 0 21px!important}
[data-testid="stSidebar"] [class*="st-key-sitrep_nav_"] button[kind="secondary"]{background:transparent!important;border-color:transparent!important;box-shadow:none!important}
[data-testid="stSidebar"] [class*="st-key-sitrep_nav_"] button[kind="primary"]{background:linear-gradient(90deg,#1689e7,#1877c9)!important;border-left:3px solid #27e0e4!important;padding-left:9px!important}
[data-testid="stVerticalBlock"]{gap:.85rem}
[data-testid="stVerticalBlockBorderWrapper"]>div{background:#fff;border-color:#dce7f5!important;border-radius:11px!important;padding:15px!important;box-shadow:0 2px 5px #1a467004}
[data-testid="stSelectbox"]>div>div,[data-testid="stDateInput"] input{border-color:#d6e2f0!important;border-radius:7px!important;background:#fff!important}
[data-testid="stButton"] button[kind="primary"],[data-testid="stDownloadButton"] button{border-radius:7px}
.report-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:16px;gap:12px}.report-head h1{font-size:27px;font-weight:800;margin:0;line-height:1.3}.report-head p{color:#536784;font-size:15px;margin:4px 0 0}
.kpi-grid{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:12px;margin:5px 0 10px}.kpi{display:flex;align-items:flex-start;gap:14px;padding:19px 16px;min-height:110px;border:1px solid var(--line);background:linear-gradient(110deg,#fff,var(--pale));border-radius:10px}.kpi-icon{display:flex;align-items:center;justify-content:center;min-width:48px;height:48px;border-radius:8px;background:var(--color);color:white;box-shadow:0 4px 10px #1d477014}.kpi svg{width:28px;height:28px}.kpi-label{font-size:11px;line-height:1.4;font-weight:700;color:#183457;margin:0 0 5px}.kpi-value{font-size:31px;line-height:1.1;font-weight:800;letter-spacing:-1px;color:#08234a}.kpi-note{color:#607795;font-size:10px;margin-top:7px}
.table-wrap{width:100%;overflow:auto;border:1px solid #e0e9f4;border-radius:8px;background:white}.sitrep-table{border-collapse:collapse;width:100%;font-size:12px;white-space:normal}.sitrep-table th{background:#eff4fa;color:#18345b;font-weight:700;text-align:left;padding:11px 12px;border-bottom:1px solid #dce7f2;white-space:nowrap}.sitrep-table td{padding:11px 12px;border-bottom:1px solid #e6eef7;border-right:1px solid #f0f4f9;color:#273e5b;max-width:330px;min-width:85px}.sitrep-table tbody tr:nth-child(even){background:#fbfdff}.sitrep-table tbody tr:hover{background:#f1f7ff}.sitrep-table tr:last-child td{border-bottom:0}.sitrep-table td:first-child{color:#0878e7;font-weight:500}.sitrep-table .num{text-align:right;font-variant-numeric:tabular-nums}.status-pill{display:inline-block;font-size:11px;font-weight:600;border-radius:5px;padding:5px 10px;white-space:nowrap;background:#e2f1ff;color:#1262a0}.status-green{background:#dcf7ea;color:#087653}.status-orange{background:#fff0cc;color:#a85d00}.status-red{background:#ffe3e7;color:#cb2941}
.brand{display:flex;gap:11px;align-items:center;padding:2px 4px 22px}.brand-symbol{color:#36a7ff}.brand-title{font-size:23px;font-weight:800;color:white}.brand-subtitle{font-size:10px;color:#d2def0;margin-top:3px}.nav-footer{font-size:10px;color:#839ab7;padding:20px 10px;border-top:1px solid #ffffff16;margin-top:24px}
@media(max-width:1050px){.kpi-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.kpi-value{font-size:27px}.report-head h1{font-size:23px}}@media(max-width:650px){.block-container{padding:1rem}.kpi-grid{gap:8px}.kpi{padding:13px 10px;gap:8px}.kpi-icon{min-width:35px;height:35px}.kpi-value{font-size:24px}.report-head{align-items:flex-start;flex-direction:column}}
</style>"""
PALETTES=[('#087fff','#eef6ff','#d4e6fb'),('#02aa83','#eefbf7','#d3eee7'),('#8054ed','#f5f0ff','#e4dafa'),('#ff9b16','#fff7ed','#f6e5cd'),('#03a7bd','#ecfaff','#d3edf4'),('#f33e54','#fff1f3','#f7dce2')]
PATHS={
'school':'<path d="M3 12l11-8 11 8M5 11v15h18V11M11 26v-8h6v8M10 12h8"/>',
'briefcase':'<rect x="3" y="9" width="22" height="17" rx="2"/><path d="M9 9V4h10v5M3 16h22M12 15v4h4v-4"/>',
'people':'<circle cx="9" cy="8" r="3"/><circle cx="19" cy="9" r="3"/><path d="M3 23v-4a6 6 0 0 1 12 0v4M17 15a5 5 0 0 1 8 4v4"/>',
'home':'<path d="M3 13L14 3l11 10M6 11v14h16V11M11 25v-9h6v9"/>',
'map':'<path d="M3 6l7-3 8 3 7-3v20l-7 3-8-3-7 3ZM10 3v20M18 6v20"/>',
'warning':'<path d="M14 3L2 25h24ZM14 11v7M14 22v1"/>',
'box':'<path d="M3 8l11-5 11 5v15l-11 5-11-5ZM3 8l11 5 11-5M14 13v15"/>',
'clock':'<circle cx="14" cy="14" r="11"/><path d="M14 7v8l5 3"/>',
'road':'<path d="M8 3L2 26h24L20 3M14 4v5M14 13v5M14 22v4"/>',
'pin':'<path d="M23 11c0 7-9 15-9 15S5 18 5 11a9 9 0 0 1 18 0Z"/><circle cx="14" cy="11" r="3"/>'}
def icon(kind): return '<svg viewBox="0 0 28 30" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'+PATHS[kind]+'</svg>'
def title(name):
 # The app renders the shared header above the filters.
 if not st.session_state.get('_shared_header'): header(name)
def header(name):
 st.markdown('<div class="report-head"><div><h1>'+escape(name)+'</h1><p>Situation Report</p></div></div>',unsafe_allow_html=True)
def metrics(items, icons=None):
 cards=[]
 for i,(label,value) in enumerate(items):
  color,pale,line=PALETTES[i%len(PALETTES)]
  kind='people' if any(t in label.lower() for t in ['person','famil','evacuee','population']) else 'home' if any(t in label.lower() for t in ['center','school','open','standby','closed']) else 'map' if 'area' in label.lower() else 'box' if 'resource' in label.lower() else 'road' if any(t in label.lower() for t in ['road','bridge','infrastructure']) else 'pin'
  if icons:kind=icons[i]
  formatted=f'{value:,.0f}' if isinstance(value,numbers.Real) else str(value)
  cards.append(f'<div class="kpi" style="--color:{color};--pale:{pale};--line:{line}"><div class="kpi-icon">{icon(kind)}</div><div><div class="kpi-label">{escape(label)}</div><div class="kpi-value">{escape(formatted)}</div><div class="kpi-note">Selected report</div></div></div>')
 st.markdown('<div class="kpi-grid" style="--n:'+str(len(items))+'">'+''.join(cards)+'</div>',unsafe_allow_html=True)
def table(df):
 if df.empty: st.info('No data for the selected filters.'); return
 def cell(v,c):
  if isinstance(v,numbers.Real): return '<td class="num">'+f'{v:,.2f}'.rstrip('0').rstrip('.')+'</td>' if not float(v).is_integer() else '<td class="num">'+f'{v:,.0f}'+'</td>'
  text=escape(str(v)); cls=''
  if c in ['status','assessment_status','verification_status','priority','accessibility']:
   lower=str(v).lower(); cls='status-green' if lower in ['open','ongoing','verified','assessed','passable'] else 'status-red' if lower in ['closed','high','not passable','restricted'] else 'status-orange'
   text=f'<span class="status-pill {cls}">{text}</span>'
  return '<td>'+text+'</td>'
 cols=list(df.columns)
 body=''.join('<tr>'+''.join(cell(row[c],c) for c in cols)+'</tr>' for _,row in df.head(200).iterrows())
 st.markdown('<div class="table-wrap"><table class="sitrep-table"><thead><tr>'+''.join('<th>'+escape(str(c).replace('_',' ').title())+'</th>' for c in cols)+'</tr></thead><tbody>'+body+'</tbody></table></div>',unsafe_allow_html=True)
 if len(df)>200:
  st.caption(f'Showing 200 of {len(df)} rows. Full data is included in exports.')
  st.dataframe(df,width='stretch',hide_index=True)
def total(df,column): return float(df[column].sum())

def calamity_cards(frame):
 if frame.empty:
  st.info('No calamity records for the selected period.'); return
 for _,row in frame.iterrows():
  status=str(row['status']); shade='status-green' if status.lower() in ['ongoing','active'] else 'status-orange'
  area='Region-wide' if str(row['municipality'])=='All' else str(row['municipality'])
  def safe(key): return escape(str(row[key]))
  st.markdown('''<style>
.calamity-card{background:white;border:1px solid #e0e9f4;border-radius:10px;overflow:hidden;margin-bottom:10px}.calamity-card-top{display:flex;align-items:center;gap:14px;padding:19px 20px;background:linear-gradient(110deg,#edf6ff,#fff);border-bottom:1px solid #e7eef7}.calamity-symbol{color:#1682ed;background:#dcecff;border-radius:10px;padding:11px;width:48px;flex-shrink:0}.calamity-symbol svg{width:26px;height:28px}.calamity-name{color:#102e54;font-size:21px;font-weight:800;line-height:1.3}.calamity-type{font-size:12px;color:#67809c;margin-top:4px}.calamity-badge{margin-left:auto}.calamity-meta{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;padding:18px 20px}.calamity-meta-label{font-size:10px;font-weight:700;letter-spacing:.45px;text-transform:uppercase;color:#7b8ca3;margin-bottom:5px}.calamity-meta-value{font-size:12px;color:#213e60;font-weight:600}.calamity-summary{margin:0 20px 16px;background:#f6f9fd;border-left:3px solid #248afb;padding:13px 15px;border-radius:5px;color:#35516f;font-size:13px;line-height:1.65}.calamity-summary b{display:block;color:#16365b;margin-bottom:5px}.calamity-warning{margin:0 20px 18px;border:1px solid #f4dfb3;background:#fff9ed;padding:12px 14px;border-radius:7px;font-size:12px;color:#886327;line-height:1.6}.calamity-warning b{color:#956100}.calamity-source{display:block;color:#927e5d;font-size:10px;margin-top:4px}@media(max-width:650px){.calamity-meta{grid-template-columns:1fr}.calamity-card-top{flex-wrap:wrap}.calamity-name{font-size:18px}.calamity-badge{margin-left:0}}
</style>'''+f'<div class="calamity-card"><div class="calamity-card-top"><div class="calamity-symbol">{icon("warning")}</div><div><div class="calamity-name">{safe("name")}</div><div class="calamity-type">{safe("type")} • {escape(area)}</div></div><span class="status-pill {shade} calamity-badge">{escape(status)}</span></div><div class="calamity-meta"><div><div class="calamity-meta-label">Date of Onset</div><div class="calamity-meta-value">{safe("onset")}</div></div><div><div class="calamity-meta-label">Latest Report</div><div class="calamity-meta-value">{safe("date")}</div></div><div><div class="calamity-meta-label">Coverage</div><div class="calamity-meta-value">{escape(area)}</div></div></div><div class="calamity-summary"><b>Situation Summary</b>{safe("summary")}</div><div class="calamity-warning"><b>Warning Information</b><br>{safe("warning")}<span class="calamity-source">Source: {safe("source")}</span></div></div>',unsafe_allow_html=True)

CSS += """<style>
.stApp{background:#f3f6fb}.block-container{max-width:1600px;padding:1.15rem 1.2rem 2rem}
[data-testid="stVerticalBlock"]{gap:.7rem}
[data-testid="stVerticalBlockBorderWrapper"]>div{background:#fff!important;border:1px solid #e1e8f2!important;border-radius:12px!important;padding:15px!important;box-shadow:0 3px 12px #24446b05}
h3{font-size:14px!important;letter-spacing:-.2px!important;margin:0!important;padding:0 0 4px!important}
.report-head{margin-bottom:0}.report-head h1{font-size:25px}.report-head p{font-size:12px;margin-top:3px}
.kpi-grid{gap:11px;margin:4px 0 5px}.kpi{min-height:96px;padding:15px 14px;border-radius:11px;align-items:center;gap:12px}.kpi-icon{min-width:43px;height:43px}.kpi svg{width:25px;height:25px}.kpi-value{font-size:29px}.kpi-label{font-size:11px;margin-bottom:4px}.kpi-note{font-size:9px;margin-top:5px}
[data-testid="stExpander"]{background:white;border:1px solid #e1e8f2;border-radius:9px;font-size:12px}
[data-testid="stSidebar"]{min-width:235px!important;max-width:235px!important}
[data-testid="stSidebar"] [data-testid="stButton"] button p{font-size:12px!important}
[data-testid="stSidebar"] [data-testid="stButton"] button{min-height:42px!important}
@media(max-width:650px){.kpi-value{font-size:23px}.block-container{padding:.8rem}}
</style>"""


CSS += """<style>
[data-testid="stVerticalBlockBorderWrapper"]:has(.sr-chart)>div{padding-bottom:20px!important;box-sizing:border-box!important;height:auto!important;min-height:0!important}
[data-testid="stVerticalBlock"]:has(>.stElementContainer .sr-chart){padding-bottom:12px!important;box-sizing:border-box!important}
</style>"""

CSS += """<style>
.table-wrap{max-width:100%;overflow-x:auto;max-height:480px;overflow-y:auto;box-sizing:border-box}
.sitrep-table th{position:sticky;top:0;z-index:1;vertical-align:middle}
.sitrep-table td{vertical-align:top!important;line-height:1.5}.sitrep-table td.num{text-align:right!important;white-space:nowrap;font-variant-numeric:tabular-nums}
.sitrep-table th,.sitrep-table td{padding:9px 12px!important}
[data-testid="stColumn"]{min-width:0}
</style>"""

CSS += '''<style>
.st-key-report_header { container-type: inline-size; }
.st-key-report_header [data-testid="stHorizontalBlock"] {
  display: grid !important;
  grid-template-columns: minmax(0, 1fr) minmax(10rem, 15rem) minmax(8rem, 12rem);
  align-items: center;
  gap: .65rem 1rem;
}
.st-key-report_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
  width: 100% !important;
  min-width: 0 !important;
}
.st-key-report_header .report-head h1 { overflow-wrap: break-word; }
@container (max-width: 660px) {
  .st-key-report_header [data-testid="stHorizontalBlock"] {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .st-key-report_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-of-type { grid-column: 1 / -1; }
}
@media (max-width: 760px) {
  [data-testid="stMain"] [data-testid="stHorizontalBlock"] {
    flex-direction: column !important;
    align-items: stretch !important;
  }
  [data-testid="stMain"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    width: 100% !important;
    flex: 0 0 auto !important;
  }
  .st-key-report_header [data-testid="stHorizontalBlock"] {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .st-key-report_header [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-of-type { grid-column: 1 / -1; }
  .overview-figures { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }
}
@container (max-width: 360px) {
  .st-key-report_header [data-testid="stHorizontalBlock"] { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 390px) {
  .st-key-report_header [data-testid="stHorizontalBlock"],
  .overview-figures { grid-template-columns: minmax(0, 1fr) !important; }
}
</style>'''
