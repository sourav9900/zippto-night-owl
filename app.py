import pandas as pd, streamlit as st
st.set_page_config(page_title='Zippto Night Owl', layout='wide')

@st.cache_data
def load():
    d = pd.read_csv('dashboard/orders.csv.gz', parse_dates=['ts'])
    d['grp'] = d.grp.fillna('unassigned')
    return d

d = load()
st.title('Zippto Night Owl: unit economics')
since = st.sidebar.checkbox('Since launch only (28 Sep)', True)
if since: d = d[d.ts >= '2026-09-28']
for label, col in [('City','city'),('Hour band (IST)','band'),('Week','week'),('Experiment group','grp')]:
    pick = st.sidebar.multiselect(label, sorted(d[col].unique()), placeholder='All')
    if pick: d = d[d[col].isin(pick)]
if d.empty:
    st.warning('No orders match these filters.'); st.stop()

def metrics(g):
    per_cust = g.customer_id.value_counts()
    return {'Orders': len(g), 'GMV (Rs)': g.gmv.sum(), 'AOV (Rs)': g.gmv.mean(), 'Margin/order (Rs)': g.cm.mean(),
            'Repeat rate %': 100*(per_cust >= 2).mean(), 'On-time %': 100*g.on_time.mean()}

for col, (k, v) in zip(st.columns(6), metrics(d).items()):
    col.metric(k, f'{v:,.0f}' if k in ('Orders','GMV (Rs)') else f'{v:,.2f}')
st.caption('Margin is after rider, packaging and night store cost (city-week store cost, including empty store-nights, split across night orders). Refunds are not deducted. Repeat rate: customers with 2+ orders in the current selection.')

st.subheader('Weekly trend')
w = pd.DataFrame({k: metrics(g) for k, g in d.groupby('week')}).T
pick = st.selectbox('Metric', w.columns, index=3)
st.line_chart(w[pick])

st.subheader('Drill-down')
def table(data, by):
    return pd.DataFrame({k: metrics(g) for k, g in data.groupby(by)}).T.round(2)
st.dataframe(table(d, 'city'), use_container_width=True)
city = st.selectbox('City', sorted(d.city.unique()))
c = d[d.city == city]
st.dataframe(table(c, 'store_id'), use_container_width=True)
store = st.selectbox('Store', sorted(c.store_id.unique()))
s = c[c.store_id == store]
st.dataframe(table(s, 'band'), use_container_width=True)
with st.expander('Order rows (latest 500)'):
    st.dataframe(s.sort_values('ts', ascending=False).head(500), use_container_width=True)
