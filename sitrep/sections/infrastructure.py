"""Infrastructure estimates, housing damage and transport accessibility."""
import pandas as pd
import streamlit as st
from ..data import num,records
from ..ui import metrics,table
from ..charts import bars,by_area

SOURCES=['Damage to Infrastructure','Roads and Bridges','Damage Houses ','Other Damages Assets','Status of Airports','Status Seaports','Water Supply','Power','Communication Lines']


@st.dialog('Exact infrastructure cost estimates',width='large')
def exact_costs(costs):
    if costs.empty:
        st.info('No cost estimates for this selection.')
        return
    exact=costs.groupby('Province',as_index=False)['PHP million'].sum()
    exact['Estimated cost (PHP)']=exact.pop('PHP million')*1e6
    exact=exact.sort_values('Estimated cost (PHP)',ascending=False)
    total=exact['Estimated cost (PHP)'].sum()
    st.markdown(f'**Total reported estimate: ₱{total:,.2f}**')
    table(exact)
    st.caption('Province totals follow the location filters. Housing damage is reported separately.')


def render(d):
    area_label=st.session_state.get('geo_group_label','City/Municipality')
    st.markdown('''<style>
    [class*="st-key-infra_panel_"]{background:#fff!important;border:1px solid #dce5ef!important;border-radius:11px!important;padding:14px!important;box-sizing:border-box}
    @media(min-width:751px){
      [data-testid="stColumn"]:has(>.stVerticalBlock .st-key-infra_panel_types),
      [data-testid="stColumn"]:has(.st-key-infra_panel_types),
      [data-testid="stColumn"]:has(.st-key-infra_panel_costs),
      [data-testid="stColumn"]:has(.st-key-infra_panel_housing),
      [data-testid="stColumn"]:has(.st-key-infra_panel_access){align-self:stretch}
      [data-testid="stColumn"]:has([class*="st-key-infra_panel_"])>[data-testid="stVerticalBlock"]{height:100%;display:flex;flex-direction:column}
      .st-key-infra_panel_types,.st-key-infra_panel_costs{min-height:230px!important;height:100%!important;flex:1}
      .st-key-infra_panel_housing,.st-key-infra_panel_access{min-height:190px!important;height:100%!important;flex:1}
    }
    .infra-note{background:#edf6ff;border-left:3px solid #168bff;border-radius:7px;padding:11px 14px;font-size:13px;color:#35516e;line-height:1.6;margin:8px 0 12px}
    </style>''',unsafe_allow_html=True)
    amount=num(d,'Damage to Infrastructure',11)
    metrics([('Damaged Infrastructure Assets',num(d,'Damage to Infrastructure',7)),
             ('Estimated Infrastructure Damage',f'₱{amount/1e6:,.2f} million'),
             ('Totally Damaged Houses',num(d,'Damage Houses ',4)),
             ('Partially Damaged Houses',num(d,'Damage Houses ',5))],icons=['road','road','home','home'])
    st.caption('Infrastructure cost estimate',help=f'Exact reported estimate: ₱{amount:,.2f}. Housing counts and road-access records are separate measures and are not added to damaged infrastructure assets.')
    frame=d['Damage to Infrastructure']
    # TYPE is the asset category; CLASSIFICATION (National) is a separate field.
    types=frame.iloc[:,4].fillna('Not specified').astype(str).str.strip().str.replace(r'\s+',' ',regex=True).str.title().replace({'Roads':'Road'})
    assets=pd.DataFrame({'Type':types,'Assets':pd.to_numeric(frame.iloc[:,7],errors='coerce').fillna(0)})
    costs=pd.DataFrame({'Province':frame['Province'].fillna('Not specified'),'PHP million':pd.to_numeric(frame.iloc[:,11],errors='coerce').fillna(0)/1e6})
    if not frame.empty:
        st.markdown(f'<div class="infra-note"><b>{num(d,"Damage to Infrastructure",7):,.0f} damaged infrastructure assets</b> · Estimated cost: <b>₱{amount/1e6:,.2f} million</b>. Housing damage is reported separately.</div>',unsafe_allow_html=True)
    left,right=st.columns(2,gap='medium')
    with left,st.container(border=True,key='infra_panel_types'):
        bars(assets,'Type','Assets','Damaged Infrastructure by Type',compact=True)
    with right,st.container(border=True,key='infra_panel_costs'):
        # Province comparisons remain useful when all infrastructure is in one region.
        grouped=costs.groupby('Province',as_index=False)['PHP million'].sum()
        grouped['Estimate']=grouped['PHP million'].map(lambda value:f'₱{value:,.2f}m')
        if grouped.empty:
            st.subheader('Estimated Damage by Province');st.info('No infrastructure damage records for this selection.')
        else:
            # Shared bars display whole numbers; use pesos in the precise accompanying table.
            bars(grouped,'Province','PHP million','Estimated Damage by Province (₱ million)',compact=True)
            if st.button('Exact cost estimates',key='infra_exact_costs',icon=':material/open_in_new:'):
                exact_costs(costs)
            st.caption('Bar labels are rounded to whole millions. Open exact cost estimates for full amounts.')
    left,right=st.columns(2,gap='medium')
    with left,st.container(border=True,key='infra_panel_housing'):
        bars(by_area(d,'Damage Houses ',{'Totally':4,'Partially':5}).melt('Municipality',var_name='Damage',value_name='Houses'),'Municipality','Houses','Housing Damage by '+area_label+'',series='Damage',compact=True,hide_zero=True)
        st.caption(f'{num(d,"Damage Houses ",4)+num(d,"Damage Houses ",5):,.0f} damaged houses reported in this selection.')
    with right,st.container(border=True,key='infra_panel_access'):
        roads=d['Roads and Bridges']
        def status(value):
            value=str(value).strip();upper=value.upper()
            if 'NPATV' in upper:return 'Not passable'
            if 'PTLV' in upper:return 'Passable to light vehicles'
            if 'PATV' in upper:return 'Passable to all vehicles'
            return value or 'Not specified'
        counts=roads.iloc[:,7].fillna('').map(status).value_counts()
        bars(pd.DataFrame({'Status':counts.index,'Records':counts.values}),'Status','Records','Road and Bridge Accessibility',compact=True)
        st.caption(f'{len(roads):,} road and bridge access records. Green: passable; amber: limited access; red: not passable.')
    left,right=st.columns(2,gap='medium')
    for column,sheet,label,key in [(left,'Status of Airports','Airport Status','airports'),(right,'Status Seaports','Seaport Status','seaports')]:
        with column,st.container(border=True,key='infra_panel_'+key):
            counts=d[sheet].iloc[:,5].fillna('Not specified').value_counts()
            bars(pd.DataFrame({'Status':counts.index,'Records':counts.values}),'Status','Records',label,compact=True)
    st.caption('Historical snapshot · All figures follow the location filters. Cost estimates remain subject to assessment.')
    with st.expander('Source records',expanded=False):
        selected=st.selectbox('Record category',SOURCES,key='infrastructure_source')
        display=records(d,selected).rename(columns={'SpotName':'Spot Name','ItemName':'Record ID','Update date and time':'Last Updated','changer':'Updated By'}).astype(object)
        table(display.where(display.notna(),'Not provided'))
