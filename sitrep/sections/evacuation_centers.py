"""Current displacement and evacuation-center counts, separate from cumulative totals."""
import pandas as pd
import streamlit as st
from ..data import num, records
from ..ui import metrics, table
from ..charts import bars, by_area


def render(d):
    area_label=st.session_state.get('geo_group_label','City/Municipality')
    st.markdown('''<style>
    [class*="st-key-evac_panel_"]{background:#fff!important;border:1px solid #dce5ef!important;border-radius:11px!important;padding:14px!important;box-sizing:border-box}
    .st-key-evac_metrics .kpi:nth-child(2){--color:#168bff!important;--pale:#eef6ff!important;--line:#d4e6fb!important}
    .st-key-evac_metrics .kpi:nth-child(3){--color:#ffad42!important;--pale:#fff7ed!important;--line:#f6e5cd!important}
    @media(min-width:751px){
      [data-testid="stColumn"]:has(.st-key-evac_panel_split)>[data-testid="stVerticalBlock"]{height:100%;display:flex;flex-direction:column}
      .st-key-evac_panel_split{height:100%!important;min-height:354px!important;flex:1;box-sizing:border-box;overflow:visible}
      .st-key-evac_panel_split .evac-split{padding:24px 0 20px}
    }
    .st-key-evac_panel_split .evac-takeaway{margin-bottom:0;box-sizing:border-box}
    .evac-takeaway{font-size:13px;color:#526c88;background:#fff7ed;border-radius:7px;padding:11px 13px;margin-top:12px;line-height:1.6}
    [class*="st-key-evac_panel_"] .sr-place,[class*="st-key-evac_panel_"] .sr-legend{color:#48617d!important}
    [class*="st-key-evac_panel_"] [data-testid="stCaptionContainer"],
    [class*="st-key-evac_panel_"] [data-testid="stCaptionContainer"] p{color:#52677f!important}
    .evac-split{display:flex;align-items:center;justify-content:center;gap:25px;padding:10px 0 8px;flex-wrap:wrap}
    .evac-ring{width:185px;height:185px;border-radius:50%;position:relative;flex-shrink:0;display:flex;align-items:center;justify-content:center}
    .evac-ring:before{content:'';position:absolute;inset:23px;background:white;border-radius:50%}
    .evac-ring-text{position:relative;text-align:center;color:#102d50}.evac-ring-text strong{display:block;font-size:25px;font-weight:800}.evac-ring-text span{display:block;font-size:11px;max-width:100px;line-height:1.4;margin:4px auto 0}
    .evac-legend{font-size:13px;color:#526c88;line-height:1.5}.evac-legend>div{margin:10px 0}.evac-legend b{display:block;color:#254262;font-size:17px}.evac-dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px}
    </style>''',unsafe_allow_html=True)
    current=num(d,'Affected population',8)
    inside=num(d,'Affected population',12)
    outside=num(d,'Affected population',16)
    total=inside+outside
    cumulative=num(d,'Affected population',7)
    with st.container(key='evac_metrics'):
        metrics([('Current Evacuation Centers',current),('Persons Inside ECs',inside),
                 ('Persons Outside ECs',outside),('Cumulative ECs Reported',cumulative)],
                icons=['home','people','people','home'])
    st.caption('Current and cumulative figures',help='Current: reported at the snapshot date. Cumulative: reported over the event period; it is not the current operating-center count and should not be added to it.')
    left,right=st.columns([1.25,1],gap='medium')
    with left:
        with st.container(border=True,key='evac_panel_regions'):
            regional=by_area(d,'Affected population',{'Inside ECs':12,'Outside ECs':16})
            regional=regional.groupby('Municipality',as_index=False)[['Inside ECs','Outside ECs']].sum()
            active=regional.loc[regional[['Inside ECs','Outside ECs']].sum(axis=1)>0]
            bars(active.melt('Municipality',var_name='Location',value_name='Persons'),
                 'Municipality','Persons','Current Displacement by '+area_label+'',series='Location',compact=True,hide_zero=True)
            zero=len(regional)-len(active)
            if zero:st.caption(f'{zero} other {"region" if zero==1 else "regions"} reported no current displacement.')
        with st.container(border=True,key='evac_panel_centers'):
            centers=by_area(d,'Affected population',{'Centers':8}).groupby('Municipality',as_index=False)['Centers'].sum()
            active_centers=centers.loc[centers.Centers>0]
            bars(active_centers,'Municipality','Centers','Current Evacuation Centers by '+area_label+'',compact=True)
            zero=len(centers)-len(active_centers)
            if zero:st.caption(f'{zero} other {"region" if zero==1 else "regions"} reported no current evacuation centers.')
    with right:
        with st.container(border=True,key='evac_panel_split'):
            st.subheader('Currently Displaced Persons')
            if total>0:
                share=inside/total*100
                st.markdown(f'''<div class="evac-split"><div class="evac-ring" role="img" aria-label="{inside:,.0f} persons inside ECs; {outside:,.0f} outside ECs" style="background:conic-gradient(#168bff 0% {share:.5f}%,#ffad42 {share:.5f}% 100%)"><div class="evac-ring-text"><strong>{total:,.0f}</strong><span>currently displaced</span></div></div>
                <div class="evac-legend"><div><span class="evac-dot" style="background:#168bff"></span>Inside ECs<b>{inside:,.0f} <small>({share:.1f}%)</small></b></div><div><span class="evac-dot" style="background:#ffad42"></span>Outside ECs<b>{outside:,.0f} <small>({100-share:.1f}%)</small></b></div></div></div>''',unsafe_allow_html=True)
                st.markdown(f'<div class="evac-takeaway"><b>{100-share:.1f}%</b> of displaced persons are outside ECs.</div>',unsafe_allow_html=True)
            else:
                st.info('No current displacement reported for this selection.')
    st.caption('Historical snapshot · All figures follow the location filters. Center capacity data is not supplied.')
    with st.expander('Source records',expanded=False):
        display=records(d,'Affected population').astype(object)
        table(display.where(display.notna(),'Not provided'))
