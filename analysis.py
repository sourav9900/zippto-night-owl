import sqlite3, numpy as np, pandas as pd
from scipy import stats
db = sqlite3.connect('zippto.db')
o = pd.read_sql('SELECT * FROM orders', db, parse_dates=['ts'])
sn = pd.read_sql('SELECT * FROM store_nights', db)
exp = pd.read_sql('SELECT e.*, c.city, c.signup_date FROM experiment e JOIN customers c USING(customer_id)', db)
o['band'] = pd.cut(o.hour, [-1,3,5,21,23], labels=['1 Night 00-04','2 Early 04-06','3 Day 06-22','4 Late 22-24'])
o['cm_var'] = o.net_revenue - o.rider_cost - o.packaging_cost
# night store cost per order: city-week cost (incl. empty store-nights) / city-week night orders
k = sn.groupby(['city','week']).cost.sum()/o[o.is_night==1].groupby(['city','week']).size()
o['store_cost'] = np.where((o.is_night==1)&(o.post==1), pd.Series(list(zip(o.city,o.week))).map(k.dropna().to_dict()).fillna(0), 0)
o['cm'] = o.cm_var - o.store_cost
assert abs(o.store_cost.sum()-sn.cost.sum()) < 1
P = o[o.post==1]

cols = ['gmv','discount','delivery_fee','net_revenue','rider_cost','packaging_cost','store_cost','cm','refund_gmv']
for name, keys in [('econ_band',['band']),('econ_band_city',['band','city'])]:
    t = P.groupby(keys, observed=True)[cols].mean().round(2); t.insert(0,'orders',P.groupby(keys,observed=True).size())
    t.to_csv(f'outputs/{name}.csv'); print(t.to_string())
W = P.groupby(['week','is_night']).agg(orders=('cm','size'), cm=('cm','mean'), aov=('gmv','mean')).round(2); W.to_csv('outputs/weekly.csv'); print(W.to_string())
N = P[P.is_night==1]
var, fixed, n = N.cm_var.mean(), sn.cost.sum(), len(N)
print('night var cm', var, 'fixed', fixed, 'orders', n, 'total', N.cm.sum(), 'cm incl refunds', (N.cm-N.refund_gmv).mean(),
      'refund 22% only', (N.cm-.22*N.refund_gmv).mean(), 'breakeven orders/store-night', (fixed/var/len(sn)) if var>0 else None, 'actual', n/len(sn))
print(P.groupby('is_night')[['on_time']].mean(), o[o.post==0].groupby('is_night').gmv.agg(['size','mean']))

# ---------- experiment (unit = assigned user) ----------
pre, post = o[o.post==0], P
def per_user(df, col=None):
    g = df.groupby('customer_id'); s = g.size() if col is None else g[col].sum()
    return exp.customer_id.map(s).fillna(0)
night, day = post[post.is_night==1], post[post.is_night==0]
exp['signup_days'] = (pd.Timestamp('2026-09-28')-pd.to_datetime(exp.signup_date)).dt.days
exp['pre_orders'] = per_user(pre); exp['pre_gmv'] = per_user(pre,'gmv'); exp['pre_cm'] = per_user(pre,'cm')
exp['night_conv'] = (per_user(night)>0).astype(float); exp['night_orders'] = per_user(night)
exp['night_cm_var'] = per_user(night,'cm_var'); exp['day_orders'] = per_user(day)
exp['total_orders'] = per_user(post); exp['total_cm_var'] = per_user(post,'cm_var')
t, c = exp[exp.experiment_group=='free_delivery'], exp[exp.experiment_group=='control']
bal = []
srm = stats.chisquare([len(t),len(c)]).pvalue
bal.append(('users (SRM p-value in last column)', len(t), len(c), srm))
for v in ['signup_days','pre_orders','pre_gmv','pre_cm']:
    bal.append((v, t[v].mean(), c[v].mean(), stats.ttest_ind(t[v],c[v],equal_var=False).pvalue))
ct = pd.crosstab(exp.city, exp.experiment_group); bal.append(('city mix (chi-square)', None, None, stats.chi2_contingency(ct)[1]))
bal = pd.DataFrame(bal, columns=['check','free','control','p_value']); bal.to_csv('outputs/balance.csv',index=False); print(bal.to_string())

res = []
def add(name, mt, mc, se):
    d = mt-mc; res.append((name, mt, mc, d, d-1.96*se, d+1.96*se, 100*d/abs(mc), 2*stats.norm.sf(abs(d/se))))
for name, v in [('Night conversion (share of users)','night_conv'),('Night orders per user','night_orders'),('Day orders per user','day_orders'),
                ('All orders per user','total_orders'),('Night variable margin per user (Rs)','night_cm_var'),('Total variable margin per user (Rs)','total_cm_var')]:
    add(name, t[v].mean(), c[v].mean(), np.sqrt(t[v].var()/len(t)+c[v].var()/len(c)))
# per-order metrics: ratio estimator with users as clusters
def ratio(users, col):
    s = users.customer_id.map(night.groupby('customer_id')[col].sum()).fillna(0); m = users.night_orders
    r = s.sum()/m.sum(); return r, np.sqrt(((s-r*m)**2).sum()/(len(users)*(len(users)-1)))/m.mean()
for name, col in [('Night AOV (Rs)','gmv'),('Night variable margin per order (Rs)','cm_var')]:
    a, sa = ratio(t,col); b, sb = ratio(c,col); add(name, a, b, np.hypot(sa,sb))
res = pd.DataFrame(res, columns=['metric','free','control','diff','ci_low','ci_high','lift_pct','p_value'])
res.to_csv('outputs/experiment.csv', index=False); print(res.round(4).to_string())

# novelty: weekly effect, plus a user-level slope test
wk = []
mat = np.zeros((len(exp), 8))
idx = dict(zip(exp.customer_id, range(len(exp))))
for (cid, w), v in night.groupby(['customer_id','week']).size().items(): mat[idx[cid], w-9] = v
isT = (exp.experiment_group=='free_delivery').values
for i in range(8):
    a, b = mat[isT,i], mat[~isT,i]; d = a.mean()-b.mean(); se = np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    wk.append((i+9, a.mean(), b.mean(), 100*d/b.mean(), 100*(d-1.96*se)/b.mean(), 100*(d+1.96*se)/b.mean()))
wk = pd.DataFrame(wk, columns=['week','free','control','lift_pct','ci_low_pct','ci_high_pct']); wk.to_csv('outputs/novelty.csv',index=False); print(wk.round(3).to_string())
x = np.arange(8)-3.5; slope = mat@x/(x**2).sum()
print('slope diff', slope[isT].mean()-slope[~isT].mean(), 'p', stats.ttest_ind(slope[isT],slope[~isT],equal_var=False).pvalue)
for label, cols_ in [('weeks 9-10',[0,1]),('weeks 15-16',[6,7])]:
    a, b = mat[isT][:,cols_].sum(1), mat[~isT][:,cols_].sum(1); print(label, a.mean()/b.mean()-1)
# retention of night habit: night users in weeks 9-12 who order at night again in weeks 13-16
for g, m in [('free',mat[isT]),('control',mat[~isT])]:
    early = m[:,:4].sum(1)>0; print('retained', g, (m[early][:,4:].sum(1)>0).mean(), early.sum())

# ---------- bonus 1: do night users order more by day? ----------
exp['adopter'] = exp.night_orders>0
g = exp.groupby('adopter').agg(users=('customer_id','size'), pre_per_week=('pre_orders','mean'), post_day=('day_orders','mean'))
g['pre_per_week'] /= 8; g['post_day_per_week'] = g.pop('post_day')/8
g.to_csv('outputs/bonus_day_orders.csv'); print(g)
chg = (exp.day_orders-exp.pre_orders)/8
a, b = chg[exp.adopter], chg[~exp.adopter]; d = a.mean()-b.mean(); se = np.sqrt(a.var()/len(a)+b.var()/len(b)); print('DiD', d, d-1.96*se, d+1.96*se)

# ---------- bonus 2: 4-week night demand forecast ----------
s = night.groupby(night.ts.dt.normalize()).size()
def fit_predict(train, horizon, trend):
    X = lambda dates, tt: np.column_stack([np.eye(7)[dates.dayofweek]] + ([tt] if trend else []))
    tt = np.arange(len(train)); beta = np.linalg.lstsq(X(train.index,tt), np.log(train.values), rcond=None)[0]
    dates = pd.date_range(train.index[-1]+pd.Timedelta(days=1), periods=horizon)
    return pd.Series(np.exp(X(dates, np.arange(len(train), len(train)+horizon))@beta), index=dates)
errs = {}
for name, f in [('weekday + trend', lambda tr: fit_predict(tr,14,True)),
                ('flat: last 4 weeks by weekday', lambda tr: fit_predict(tr[-28:],14,False))]:
    p = f(s[:-14]); errs[name] = float((abs(p-s[-14:])/s[-14:]).mean()*100)
best = min(errs, key=errs.get)
fc = fit_predict(s, 28, True) if best=='weekday + trend' else fit_predict(s[-28:], 28, False)
band = errs[best]/100
pd.DataFrame({'date':fc.index.date,'forecast':fc.round(),'low':(fc*(1-2*band)).round(),'high':(fc*(1+2*band)).round()}).to_csv('outputs/forecast.csv',index=False)
print(errs, best, fc.resample('7D').sum(), s.resample('7D').sum())

# data for dashboard
d = o[['order_id','customer_id','store_id','city','ts','week','band','grp','gmv','on_time','cm','is_night']].copy()
d['gmv']=d.gmv.round(2); d['cm']=d.cm.round(2)
d.to_csv('dashboard/orders.csv.gz', index=False)

# ---------- robustness: covariate-adjusted effect ----------
X = np.column_stack([np.ones(len(exp)), isT.astype(float), exp.signup_days, exp.pre_orders, pd.get_dummies(exp.city, drop_first=True).astype(float)])
for v in ['night_orders','night_cm_var']:
    b = np.linalg.lstsq(X, exp[v].values, rcond=None)[0]; print('adjusted effect', v, b[1])
# ---------- scenarios, 8-week basis (assumes control-group behaviour for everyone) ----------
ctrl = N[N.grp=='control']; scale = len(exp)/len(c)
rows = []
for city in ['Bengaluru','Mumbai','Gurugram','Hyderabad']:
    x = ctrl[ctrl.city==city]; contrib = x.cm_var.sum()*scale
    actual = N[N.city==city].cm.sum()
    for stores in [4,3,2]:
        rows.append((city, stores, round(actual), round(contrib - stores*56*2300), round(len(x)*scale/56/stores,1), round(2300/x.cm_var.mean(),1)))
sc = pd.DataFrame(rows, columns=['city','night_stores','actual_profit','paid_fee_profit','orders_per_store_night','breakeven_orders']); sc.to_csv('outputs/scenarios.csv', index=False); print(sc.to_string())
