"""Independent raw-only Python derivation; imports no SQL runner or case builder."""
import argparse
from collections import Counter,defaultdict
import csv
from datetime import date
import hashlib
import json
from pathlib import Path


def day(text):
    try:
        parsed=date.fromisoformat(text)
        return parsed if len(text)==10 and parsed.isoformat()==text else None
    except (ValueError,TypeError):return None


def number(text,maximum):
    if not isinstance(text,str) or not text.isascii() or not text.isdigit() or text.startswith('0'):return None
    value=int(text)
    return value if 0<value<=maximum else None


def records(path):
    with path.open(encoding='utf-8',newline='') as stream:return list(csv.DictReader(stream))


def solve(orders,prices):
    payloads={};blocked=set()
    for p in prices:
        key=tuple(p[f] for f in ('product_id','currency','valid_from','valid_to','unit_price_cents'))
        payloads.setdefault(key,[]).append(p['history_row_id'])
        start,end=day(p['valid_from']),day(p['valid_to']) if p['valid_to'] else None
        if not start or (p['valid_to'] and (not end or end<=start)):blocked.add((p['product_id'],p['currency']))
    unique=[]
    for (product,currency,begin,end,raw_price),source_ids in payloads.items():
        start,finish=day(begin),day(end) if end else None
        valid=bool(start and (not end or (finish and start<finish)))
        unique.append((product,currency,start,finish,valid,number(raw_price,1000000),min(source_ids)))
    rows=[]
    for o in orders:
        when=day(o['ordered_on']);qty=number(o['quantity'],1000)
        product=o['product_id'];currency=o['currency']
        valid=bool(o['order_id'] and when and qty and product and product[0].isalpha() and product==product.upper() and all(c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-' for c in product) and currency in ('ZAR','USD'))
        matches=[p for p in unique if valid and p[0]==product and p[1]==currency and p[4] and p[2]<=when and (p[3] is None or when<p[3])]
        if not valid:status='invalid_order'
        elif not (date(2026,3,1)<=when<date(2026,5,1)):status='outside_window'
        elif (product,currency) in blocked:status='blocked_history'
        elif not matches:status='unmatched_history'
        elif len(matches)>1:status='overlap_history'
        elif matches[0][5] is None:status='unsupported_price'
        else:status='include'
        ok=status=='include';selected=matches[0] if ok else None
        rows.append({**o,'candidate_count':len(matches),'disposition':status,'history_source':selected[6] if ok else None,'unit_price_cents':selected[5] if ok else None,'catalogue_value_cents':qty*selected[5] if ok else None})
    rows.sort(key=lambda r:r['order_line_id'])
    counted=[r for r in rows if r['disposition']=='include'];totals=defaultdict(int);monthly=defaultdict(int)
    for r in counted:totals[r['currency']]+=r['catalogue_value_cents'];monthly[(r['ordered_on'][:7],r['currency'])]+=r['catalogue_value_cents']
    joined=[(o,p) for o in orders for p in prices if o['product_id']==p['product_id']]
    naive_values=[number(o['quantity'],1000)*number(p['unit_price_cents'],1000000) for o,p in joined if number(o['quantity'],1000) and number(p['unit_price_cents'],1000000)]
    result={'raw_order_lines':len(orders),'distinct_source_orders':len({o['order_id'] for o in orders}),'included_lines':len(counted),'included_orders':len({o['order_id'] for o in counted}),'dispositions':dict(sorted(Counter(r['disposition'] for r in rows).items())),'raw_price_rows':len(prices),'canonical_price_rows':len(payloads),'identical_price_copies_collapsed':len(prices)-len(payloads),'catalogue_value_cents_by_currency':dict(sorted(totals.items())),'monthly':[{'month':m,'currency':c,'catalogue_value_cents':v} for (m,c),v in sorted(monthly.items())],'naive_product_only_join_rows':len(joined),'naive_invalid_mixed_currency_sum_cents':sum(naive_values) if naive_values else None}
    return rows,result


def check(pack):
    sealed={}
    # Calculate and seal all answers from raw inputs before opening any candidate key.
    for variant in ('worked','guided','independent','difficult'):
        sealed[variant]=solve(records(pack/'raw'/variant/'orders.csv'),records(pack/'raw'/variant/'price_history.csv'))
    digest=hashlib.sha256(json.dumps(sealed,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    differences=[]
    for variant,(rows,summary) in sealed.items():
        candidate=records(pack/'solutions'/variant/'decision_log.csv')
        normal=[{k:'' if v is None else str(v) for k,v in row.items()} for row in rows]
        if candidate!=normal:differences.append(variant+' decision rows')
        if json.loads((pack/'solutions'/variant/'expected_metrics.json').read_text())!=summary:differences.append(variant+' metrics')
    if differences:raise AssertionError(differences)
    return {'independent_raw_derivation_sha256':digest,'variants':4,'order_lines_compared':sum(len(r) for r,m in sealed.values()),'price_rows_compared':sum(m['raw_price_rows'] for r,m in sealed.values()),'differences':0,'method':'Python calendar/date and integer loops; no SQL/builder imports; all raw derivations sealed before reading candidate files. This is a separate programmatic implementation, not an independent human review.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--pack',type=Path,default=Path(__file__).resolve().parents[1]/'content/case-packs/sql-join-v1');args=parser.parse_args()
    print(json.dumps(check(args.pack),indent=2))
