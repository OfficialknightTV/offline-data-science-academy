"""Build frozen synthetic SQL cardinality cases; never overwrite changed raw inputs."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
ORDER_FIELDS = ['order_line_id','order_id','ordered_on','product_id','currency','quantity']
PRICE_FIELDS = ['history_row_id','product_id','currency','valid_from','valid_to','unit_price_cents']
VARIANTS = ('worked','guided','independent','difficult')


def encoded_csv(fields, rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    return stream.getvalue().encode()


def inputs(variant):
    orders, prices = [], []
    def order(n, day, product, qty, currency='ZAR', oid=None):
        orders.append(dict(zip(ORDER_FIELDS,[f'{variant[0].upper()}-L{n:03}',oid or f'{variant[0].upper()}-O{n:03}',day,product,currency,str(qty)])))
    def price(product, start, end, cents, currency='ZAR'):
        prices.append(dict(zip(PRICE_FIELDS,[f'{variant[0].upper()}-H{len(prices)+1:03}',product,currency,start,end,str(cents)])))
    if variant == 'worked':
        for product, values in [('P001',[1000,1200,1400]),('P002',[500,700,900])]:
            for (start,end),cents in zip([('2026-01-01','2026-04-01'),('2026-04-01','2026-05-01'),('2026-05-01','')],values):
                price(product,start,end,cents)
        for n,(day,p,q) in enumerate([('2026-03-31','P001',2),('2026-04-01','P001',1),('2026-04-15','P002',3),('2026-04-30','P002',1)],1):
            order(n,day,p,q)
    elif variant == 'guided':
        for p in range(1,11):
            for month in range(1,7):
                price(f'P{p:03}',f'2026-{month:02}-01',f'2026-{month+1:02}-01',700+p*73+(month-1)*40)
        for n in range(1,101):
            order(n,f'2026-{3 if n%2 else 4:02}-{1+(n*7)%28:02}',f'P{1+(n-1)%10:03}',1+n%4)
    else:
        for p in range(1,8):
            for month,end,offset in [(1,'2026-03-01',0),(3,'2026-04-01',95),(4,'2026-06-01',190),(6,'',285)]:
                if p == 5 and month == 3:
                    continue
                value = 1200+p*91+offset+(170 if variant=='difficult' else 0)
                price(f'P{p:03}',f'2026-{month:02}-01',end,'' if p==3 and month==4 else 0 if p==6 and month==4 else value)
        original = next(x for x in prices if x['product_id']=='P001' and x['valid_from']=='2026-03-01')
        price(original['product_id'],original['valid_from'],original['valid_to'],original['unit_price_cents'])
        price('P002','2026-03-15','2026-04-15',1599 if variant=='independent' else 2149)
        price('P004','2026-01-01','',400,'USD')
        count = 83 if variant=='independent' else 62
        if variant == 'difficult':
            price('P001','2026-03-20','2026-04-20',original['unit_price_cents'])
            price('P002','2026-04-01','',2299)
            price('P004','2026-02-30','2026-05-01',1000)
            price('P007','2026-01-01','',625,'USD')
        for n in range(1,count+1):
            day=f'2026-{4 if n%3==0 else 3:02}-{1+(n*11)%28:02}'
            product=f'P{1+(n-1)%7:03}'
            if n==11 or (variant=='difficult' and n==27):product='P999'
            currency='USD' if variant=='difficult' and (n%11==0 or n in {7,14}) else 'ZAR'
            if n==count:day='2026-07-05'
            if variant=='difficult' and n==17:day='04/05/2026'
            qty=0 if variant=='difficult' and n==26 else 1+(n*3)%5
            oid=f'D-O{1+(n-1)//2:03}' if variant=='difficult' else None
            order(n,day,product,qty,currency,oid)
    return {'orders.csv':encoded_csv(ORDER_FIELDS,orders),'price_history.csv':encoded_csv(PRICE_FIELDS,prices)}


def load_runner(pack):
    spec=importlib.util.spec_from_file_location('sql_case_workspace',pack/'tools/run_sql.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def metrics(db, rows):
    included=[r for r in rows if r['disposition']=='include']
    totals=defaultdict(int);monthly=defaultdict(int)
    for r in included:
        totals[r['currency']]+=r['catalogue_value_cents']
        monthly[(r['ordered_on'][:7],r['currency'])]+=r['catalogue_value_cents']
    naive=db.execute('SELECT COUNT(*) AS rows, SUM(o.quantity_int*p.price_int) AS mixed_cents FROM orders o JOIN price_history p ON o.product_id=p.product_id').fetchone()
    raw_prices=db.execute('SELECT COUNT(*) FROM price_history').fetchone()[0]
    canonical_prices=db.execute('SELECT COUNT(*) FROM (SELECT DISTINCT product_id,currency,valid_from,valid_to,unit_price_cents FROM price_history)').fetchone()[0]
    return {'raw_order_lines':len(rows),'distinct_source_orders':len({r['order_id'] for r in rows}), 'included_lines':len(included),'included_orders':len({r['order_id'] for r in included}), 'dispositions':dict(sorted(Counter(r['disposition'] for r in rows).items())), 'raw_price_rows':raw_prices,'canonical_price_rows':canonical_prices,'identical_price_copies_collapsed':raw_prices-canonical_prices,'catalogue_value_cents_by_currency':dict(sorted(totals.items())), 'monthly':[{'month':m,'currency':c,'catalogue_value_cents':v} for (m,c),v in sorted(monthly.items())], 'naive_product_only_join_rows':naive['rows'],'naive_invalid_mixed_currency_sum_cents':naive['mixed_cents']}


def generated(pack):
    runner=load_runner(pack);result={}
    sql=(pack/'solutions/reconcile.sql').read_text(encoding='utf-8-sig')
    for variant in VARIANTS:
        for name,data in inputs(variant).items():result[f'raw/{variant}/{name}']=data
        fields,rows=runner.query(pack,variant,sql)
        db=runner.connect(pack,variant)
        try:summary=metrics(db,rows)
        finally:db.close()
        result[f'solutions/{variant}/decision_log.csv']=encoded_csv(fields,rows)
        result[f'solutions/{variant}/expected_metrics.json']=(json.dumps(summary,indent=2)+'\n').encode()
        running=[];totals=defaultdict(int)
        for row in sorted((r for r in rows if r['disposition']=='include'),key=lambda r:(r['ordered_on'],r['order_line_id'])):
            totals[row['currency']]+=row['catalogue_value_cents']
            running.append({'order_line_id':row['order_line_id'],'ordered_on':row['ordered_on'],'currency':row['currency'],'catalogue_value_cents':row['catalogue_value_cents'],'running_currency_cents':totals[row['currency']]})
        result[f'solutions/{variant}/running_values.csv']=encoded_csv(['order_line_id','ordered_on','currency','catalogue_value_cents','running_currency_cents'],running)
    return result


def manifest(pack):
    return {'id':'sql-join-v1','version':'1.0.0','files':[{'path':p.relative_to(pack).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(pack.rglob('*')) if p.is_file() and p.name!='MANIFEST.json' and '__pycache__' not in p.parts]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pack',type=Path,default=ROOT/'content/case-packs/sql-join-v1')
    parser.add_argument('--write',action='store_true');parser.add_argument('--check',action='store_true')
    args=parser.parse_args();pack=args.pack.resolve()
    # Write frozen inputs first so the SQL result is calculated from those files.
    for variant in VARIANTS:
        for name,data in inputs(variant).items():
            path=pack/'raw'/variant/name
            if path.exists() and path.read_bytes()!=data:raise ValueError('Refusing to replace changed raw: '+str(path))
            if args.write:path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    expected=generated(pack)
    if args.write:
        for name,data in expected.items():
            path=pack/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        (pack/'MANIFEST.json').write_text(json.dumps(manifest(pack),indent=2)+'\n',encoding='utf-8',newline='\n')
    if args.check:
        for name,data in expected.items():assert (pack/name).read_bytes()==data,name
        assert json.loads((pack/'MANIFEST.json').read_text())==manifest(pack),'Manifest differs'
    print(json.dumps({v:json.loads(expected[f'solutions/{v}/expected_metrics.json']) for v in VARIANTS},indent=2))


if __name__=='__main__':main()
