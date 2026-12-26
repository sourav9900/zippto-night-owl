"""Build zippto.db from the raw zip, run the cleaning SQL and the 12 questions."""
import json, re, sqlite3, zipfile, pandas as pd

z = zipfile.ZipFile('data/zippto_night_owl_v1.1.zip')
read = lambda name: pd.read_csv(z.open(next(n for n in z.namelist() if n.endswith(name))))
db = sqlite3.connect('zippto.db')
for table, f in [('raw_orders','orders.csv'),('stores','stores.csv'),('customers','customers.csv'),
                 ('experiment','experiment_assignment.csv'),('rider_cost','cost_rider_by_hour.csv')]:
    read(f).to_sql(table, db, index=False, if_exists='replace')
cs = json.load(z.open(next(n for n in z.namelist() if n.endswith('cost_sheet.json'))))
pd.DataFrame([{'margin': cs['gross_margin_on_goods'], 'packaging': cs['packaging_cost_per_order'],
               'store_night': cs['night_store_cost_per_store_per_night_inr']}]).to_sql('params', db, index=False, if_exists='replace')
db.executescript(open('sql/01_clean.sql').read())

one = lambda q: db.execute(q).fetchone()[0]
steps = [
 ('Raw rows', one('SELECT COUNT(*) FROM raw_orders')),
 ('After removing duplicate order_ids', one('SELECT COUNT(*) FROM dedup')),
 ('After removing test orders', one('SELECT COUNT(*) FROM dedup WHERE is_test=0')),
 ('After moving refund rows to a lookup', one("SELECT COUNT(*) FROM dedup WHERE is_test=0 AND status<>'REFUNDED'")),
 ('Delivered orders (cancelled removed)', one('SELECT COUNT(*) FROM orders'))]
issues = [
 ('Duplicate rows (same order_id)', one('SELECT (SELECT COUNT(*) FROM stg)-(SELECT COUNT(*) FROM dedup)'), 'Keep one row per order_id'),
 ('UTC timestamps (legacy_pos)', one("SELECT COUNT(*) FROM raw_orders WHERE created_at LIKE '%Z'"), 'Add 5h30m before any night/launch logic'),
 ('Non-standard city spelling', one("SELECT COUNT(*) FROM raw_orders WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')"), 'Map 13 spellings to 4 cities'),
 ('Test orders (C_TEST_QA, GMV 1)', one('SELECT COUNT(*) FROM raw_orders WHERE is_test=1'), 'Exclude (raw count, incl. copies)'),
 ('Refunds as negative rows', one("SELECT COUNT(*) FROM raw_orders WHERE status='REFUNDED'"), 'Net against parent order; not counted as orders'),
 ('Cancelled orders', one("SELECT COUNT(*) FROM raw_orders WHERE status='CANCELLED'"), 'Exclude (only delivered orders count)')]
pd.DataFrame(steps, columns=['step','rows']).to_csv('outputs/row_counts.csv', index=False)
pd.DataFrame(issues, columns=['issue','raw_rows_affected','fix']).to_csv('outputs/data_quality.csv', index=False)

md = ['# Answer table']
for block in re.split(r'^-- (?=Q\d)', open('sql/02_questions.sql').read(), flags=re.M)[1:]:
    qid, sql = block.split('\n', 1)
    res = pd.read_sql(sql, db)
    head = '| ' + ' | '.join(res.columns) + ' |\n|' + '---|'*len(res.columns)
    rows = '\n'.join('| ' + ' | '.join(f'{v:,}' if not isinstance(v,str) else v for v in r) + ' |' for r in res.itertuples(index=False))
    md.append(f'## {qid}\n\n{head}\n{rows}\n\n```sql\n{sql.strip()}\n```')
    print(qid); print(res.to_string(index=False))
open('outputs/answers.md','w').write('\n\n'.join(md))
print(steps, issues, sep='\n')
print('night pre-launch', one('SELECT COUNT(*) FROM orders WHERE is_night AND NOT post'),
      'empty store-nights', one('SELECT COUNT(*) FROM store_nights s WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.store_id=s.store_id AND date(o.ts)=s.night AND o.is_night)'),
      'non-enabled night orders', one('SELECT COUNT(*) FROM orders o JOIN stores s USING(store_id) WHERE is_night AND post AND night_enabled=0'),
      'city mismatch', one('SELECT COUNT(*) FROM orders o JOIN stores s USING(store_id) WHERE o.city<>s.city'))
