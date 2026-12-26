import pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, textwrap
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
ss = getSampleStyleSheet(); P = lambda t, s='BodyText': Paragraph(t, ss[s]); H = lambda t: P(t,'Heading2')
def T(rows, widths=None):
    t = Table([[P(str(c)) for c in r] for r in rows], colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8ecf5')),('VALIGN',(0,0),(-1,-1),'TOP')])); return t
def csv(n, r=2):
    d = pd.read_csv(f'outputs/{n}.csv').round(r).astype(object).fillna('-')
    if 'p_value' in d: d['p_value'] = pd.read_csv(f'outputs/{n}.csv').p_value.map(lambda p: '<0.001' if p<0.001 else f'{p:.3f}')
    return T([list(d.columns)]+d.values.tolist())

memo = [P('CFO memo: Zippto Night Owl','Title'),
 P('<b>Decision:</b> Do not continue nights in their current form. (1) End free night delivery now. (2) Keep nights in Bengaluru and Mumbai with the Rs 25 fee and 3 night stores each, as a 4-week test. (3) Pause nights in Gurugram and Hyderabad.'),
 H('Evidence (28 Sep to 22 Nov, delivered orders)'),
 P('<b>1. Nights lose money.</b> Contribution is -Rs 21.52 per night order against +Rs 97.17 by day: a loss of about Rs 6.3 lakh in 8 weeks. Before store cost a night order makes Rs 48.7, but the Rs 2,300 store-night needs about 47 orders and gets 33. All four cities are negative: Bengaluru -1.8, Mumbai -9.4, Gurugram -50.7, Hyderabad -52.1.'),
 P('<b>2. Free delivery buys orders at a loss, and the effect faded.</b> Randomised test: night orders per user +14.9% (95% CI about 10% to 19%), but night margin per user -31% (Rs -12.5, CI -14.2 to -10.8). The order lift was +37% in week 9 and 0% (CI -7% to +7%) in week 16.'),
 P('<b>3. No sign that nights build wider spending.</b> Free delivery did not measurably raise day orders (+1.0%, CI -0.8% to +2.7%). Night users changed their day ordering no more than others did. 85.7% of night customers ordered at night twice or more, so a habit exists among them, but it does not yet pay for itself.'),
 H('What the plan could deliver'),
 P('With everyone paying the fee and 3 stores per city, Bengaluru would make about Rs 2.0 lakh and Mumbai Rs 1.2 lakh per 8 weeks, <b>if demand is fully retained</b>. They break even if they retain about 66% (Bengaluru) and 76% (Mumbai) of it.'),
 H('Risks and triggers'),
 P('• Closing one store per city may lengthen deliveries and lose orders; these figures do not model that. • Margin excludes refunds, as the cost sheet defines it; counting them in full makes nights -Rs 34.4 per order. • Eight weeks and one season of data; holidays may differ. • Pausing two cities may upset loyal night users.'),
 P('<b>Review after 4 weeks:</b> extend if each kept city averages at least 37 night orders per store-night and on-time delivery stays near 80%. Otherwise pause nights.')]
SimpleDocTemplate('outputs/cfo_memo.pdf', pagesize=A4, topMargin=40, bottomMargin=40).build(list(memo))

nv = pd.read_csv('outputs/novelty.csv')
plt.figure(figsize=(7,2.8)); plt.errorbar(nv.week, nv.lift_pct, yerr=[nv.lift_pct-nv.ci_low_pct, nv.ci_high_pct-nv.lift_pct], fmt='o-', capsize=3)
plt.axhline(0,color='grey'); plt.ylabel('Night-order lift %'); plt.xlabel('Week'); plt.tight_layout(); plt.savefig('outputs/novelty.png', dpi=150); plt.close()

story = memo + [PageBreak(), H('M1. Data quality'), csv('data_quality'), Spacer(1,8), csv('row_counts'),
 P('Raw issue counts overlap (a duplicate can also be UTC). Checks: converted UTC rows follow the same hourly pattern as app rows. Every refund links to a delivered order and is stamped 6 hours after it, so refunds take the parent order’s time. No city or store mismatches and no empty store-nights.'),
 H('M2. Unit economics'), P('Contribution = 22% x (GMV - discount) + delivery fee - rider cost - packaging - night store cost. Store cost covers 16 stores x 56 nights = Rs 20.6 lakh. Band and city figures are per order, since launch.'),
 T([['Band','City','Orders','AOV','Net rev.','Rider','Pack','Store','Margin']]+[[r.band[2:],r.city,r.orders,r.gmv,r.net_revenue,r.rider_cost,r.packaging_cost,r.store_cost,r.cm] for r in pd.read_csv('outputs/econ_band_city.csv').itertuples()], [70,66,42,44,48,34,34,40,46]), PageBreak(), H('Scenarios (8 weeks, all users paying the fee)'), csv('scenarios',1),
 H('M4. Experiment'), P('Unit: assigned user (42,000). Intervals are 95%; per-order metrics cluster by user. Group sizes show no sample ratio mismatch (p = 0.34). Pre-launch orders, GMV, margin and city mix are balanced. Signup age differs by 3 days (p = 0.009); adjusting for it, pre-orders and city leaves the effects unchanged.'),
 csv('balance',3), Spacer(1,8), csv('experiment',3), Image('outputs/novelty.png', width=480, height=192),
 P('The weekly lift declines (user-level slope test p &lt; 0.001). Weeks 9-10 averaged +32%, weeks 15-16 +4%. Conversion did not change significantly; the gain came from more orders per night user.'),
 P('<b>Could the result be wrong?</b> Users may share accounts or households, which would blur the groups. The fee effect may differ outside these 8 weeks. Many metrics were tested, so the borderline total-margin result (p = 0.02) is weaker evidence than the night-margin result. Long-term retention beyond week 16 is unknown.'),
 H('Bonus 1. Do night users order more by day?'), csv('bonus_day_orders',3), P('No. Change from pre-launch, night users minus others: -0.007 day orders a week (95% CI -0.014 to +0.001). Night users chose to be night users, so this comparison is descriptive; the randomised day-order result above points the same way.'),
 H('Bonus 2. 4-week night demand forecast'), P('About 3,570 night orders a week (roughly 14,300 over 4 weeks). Method: average of the last 4 weeks by weekday, which beat a weekday-plus-trend model on a 2-week holdout (error 3.7% against 4.4% of daily orders). It assumes the current half-free pricing and no holidays; ending free delivery would probably lower demand.'),
 PageBreak(), H('M3. The 12 answers and queries')]
for block in open('outputs/answers.md').read().split('## ')[1:]:
    q, rest = block.split('\n',1); table = [l for l in rest.split('```')[0].strip().split('\n') if not l.startswith('|---')]
    story += [P(q,'Heading3'), T([l.strip('| ').split(' | ') for l in table]), Preformatted('\n'.join(textwrap.fill(l,120,subsequent_indent='  ') for l in rest.split('```sql\n')[1].split('```')[0].split('\n')), ss['Code'].clone('c', fontSize=6.5, leading=8, leftIndent=0))]
story += [P('Queries run on the tables built by sql/01_clean.sql. Q2 and Q9 assign refunds to the parent order. Q10 counts all extra copies of an order_id, including refund and test rows.'),
 H('M7. AI judgment'),
 P('<b>Where AI helped:</b> Claude (Anthropic) profiled the raw files, wrote the cleaning SQL, analysis, dashboard code and report drafts.'),
 P('<b>How it was checked:</b> UTC conversion was tested against the hourly pattern of app orders; Q1, Q3 and Q4 were recomputed independently in pandas from the raw file and matched; allocated store cost was asserted to equal stores x nights x Rs 2,300; the experiment effect was re-estimated with covariate adjustment.'),
 P('<b>Where it was wrong:</b> its first profiling pass classified every row by its own timestamp, refund rows included. That suggested 1,473 night orders before night delivery had launched, and night orders at stores without night service. Both were refunds stamped 6 hours after evening orders. Linking each refund to its parent order removed the anomaly.')]
SimpleDocTemplate('outputs/report.pdf', pagesize=A4, leftMargin=36, rightMargin=36).build(story)
