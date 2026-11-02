"""Reproduce the complete case answers offline with the supplied SQL."""
import argparse
from collections import Counter,defaultdict
import csv
import json
from pathlib import Path
import sqlite3
import sys
PACK=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PACK/'tools'))
import run_sql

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


def normal(rows):
    return [{key:'' if value is None else str(value) for key,value in row.items()} for row in rows]

def read_rows(path):
    with path.open(encoding='utf-8',newline='') as stream:return list(csv.DictReader(stream))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pack',type=Path,default=PACK)
    parser.add_argument('--compare',action='store_true')
    args=parser.parse_args();results={}
    for variant in run_sql.VARIANTS:
        _,rows=run_sql.query(args.pack,variant,(args.pack/'solutions/reconcile.sql').read_text(encoding='utf-8'))
        _,running=run_sql.query(args.pack,variant,(args.pack/'solutions/running_values.sql').read_text(encoding='utf-8'))
        db=run_sql.connect(args.pack,variant)
        try:summary=metrics(db,rows)
        finally:db.close()
        if args.compare:
            assert normal(rows)==read_rows(args.pack/'solutions'/variant/'decision_log.csv'),variant+' decision log'
            assert normal(running)==read_rows(args.pack/'solutions'/variant/'running_values.csv'),variant+' running window'
            assert summary==json.loads((args.pack/'solutions'/variant/'expected_metrics.json').read_text()),variant+' metrics'
        results[variant]=summary
    print(json.dumps({'python':sys.version.split()[0],'sqlite':sqlite3.sqlite_version,'comparison':'passed' if args.compare else 'not requested','results':results},indent=2))
