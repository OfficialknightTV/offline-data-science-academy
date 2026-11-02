"""Build the fictional, versioned shop pilot with standard-library-only exact money.

Raw files are frozen: --write never replaces an existing raw byte with different data.
The default --check compares every expected generated artifact without changing files.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import io
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'content/case-packs/shop-revenue-v1'
VARIANTS = {'worked': (16, 2, 3, 4, 0), 'guided': (128, 10, 64, 16, 1),
            'independent': (144, 12, 38, 20, 2), 'difficult': (160, 16, 76, 24, 3)}
SALES_FIELDS = ['export_row_id','transaction_line_id','order_id','date_text','date_format_hint',
                'record_type','original_transaction_line_id','product_id','quantity','unit_price','line_amount','currency']
PRODUCT_FIELDS = ['price_record_id','product_id','product_name','category','unit_price','currency']
POLICY = {
 'pack_id':'shop-revenue-v1','policy_version':'1.0.0','fictional_shop':'Luma Corner Shop',
 'reporting_start':'2026-03-01','reporting_end':'2026-04-30','months':['2026-03','2026-04'],
 'currency':'ZAR','money_unit':'integer cents in answers; decimal point and at most two decimal places in raw CSV',
 'raw_sales_columns':SALES_FIELDS,'raw_product_columns':PRODUCT_FIELDS,
 'normalization':{
  'identifiers':'Strip outer whitespace and uppercase export/transaction/order/original/product IDs, record_type, currency and date_format_hint. Product names/category strip whitespace only.',
  'quantity':'Positive integer text matching [1-9][0-9]* after trim. 02 and 2.0 are invalid.',
  'money':'Blank means missing. Nonblank text must match digits with optional decimal point and 1-2 decimal digits; positive exact cents only. 12, 12.0 and 12.00 are equal; commas, signs, currency symbols and scientific notation are not parsed.',
  'duplicates':'Group by normalized nonblank transaction_line_id before other checks. Compare all business fields excluding export_row_id after normalization; valid money representations compare by exact cents. Quantity and date_text remain trimmed text, not numerically/date normalized. If every payload agrees, retain smallest normalized export_row_id and mark others duplicate_exact. If payloads conflict, quarantine EVERY row of that transaction key. Missing transaction keys quarantine individually.',
  'lookup':'Collapse product records with equal normalized product_id/name/category/price/currency, ignoring price_record_id; retain smallest price_record_id. Conflicting records for a product_id make the key unusable, even when a transaction price is explicit. Unknown product IDs quarantine. There are no price effective dates; do not guess which conflicting row is authoritative.',
  'date':'YYYY-MM-DD accepts ISO or blank hint. Numeric a/b/YYYY uses DMY or MDY supplied metadata. With blank hint, a>12 resolves DMY, b>12 resolves MDY, a==b resolves the same date; distinct a,b both<=12 quarantine as ambiguous_date. Impossible dates and hint/pattern disagreement quarantine as invalid_date. Never use machine locale as evidence.',
  'price':'Explicit valid transaction unit_price is authoritative (including a promotion); otherwise use the resolved product lookup price. The supplied coherent catalogue prices apply throughout both reporting months.',
  'amount':'Missing line_amount is calculated as quantity multiplied by effective unit price. A provided amount must equal that product exactly in cents; otherwise quarantine amount_mismatch. Raw return amounts are positive absolute credit amounts, not already signed.',
  'returns':'A RETURN must link to one valid deduplicated SALE, match product, currency and original effective unit price, and occur on/after that sale. Valid out-of-window originals can validate in-window returns, but their sale amounts are excluded from reporting. Group ALL otherwise eligible returns across the supplied export by original: if cumulative returned units exceed sold units, quarantine ALL returns in that group. No first-come allocation or partial correction is invented. Invalid returns are not part of an otherwise-eligible group.',
  'window':'After identity/date/price/amount and return validation, include events within reporting_start..reporting_end inclusive; mark other valid events exclude with out_of_window. Invalid out-of-window records still quarantine rather than disappear.',
 },
 'validation_priority':['missing_transaction_key','conflicting_transaction_key','duplicate_exact','missing_order_id','invalid_record_type','unsupported_currency','invalid_quantity','unknown_product','conflicting_lookup_key','invalid_date_or_ambiguous_date','sale_has_original_reference','invalid_price','invalid_amount','amount_mismatch','return_missing_original','return_original_not_valid_sale','return_product_currency_mismatch','return_before_sale','return_price_mismatch','cumulative_returns_exceed_sale','out_of_window','included'],
 'kpi':{
  'name':'Net sales activity in the supplied event window, in ZAR cents',
  'formula':'Sum accepted SALE quantity*effective_price minus accepted RETURN quantity*original_price, grouped by event month.',
  'reconciliation':'Raw rows = include + duplicate + quarantine + exclude. Net cents = gross accepted sale cents minus positive accepted refund cents. Net units = sold units minus returned units.',
  'comparison':'April net minus March net. Percentage change = 100*(April net-March net)/March net, rounded half up to 2 decimal places; undefined when March net is zero.',
  'denominators':'Count accepted SALE transaction lines and distinct in-window SALE order IDs separately. Raw export rows are not orders. No average-order-value claim is made because returns can relate to sales outside the reporting month.',
  'limits':'Fictional event activity only, not audited accounting revenue, profit, customer demand or evidence that a real promotion caused a change. Quarantined values are unresolved and not treated as zero. The export is a closed classroom snapshot; missing originals outside it remain unresolved.'
 },
 'licence':{'raw_synthetic_data':'CC0 1.0 Universal','url':'https://creativecommons.org/publicdomain/zero/1.0/','exclusions':'The MBANI artwork, Academy software, third-party documentation and instructional text are not relicensed by this data dedication.'},
}


def money(cents):
    return f'{Decimal(cents)/100:.2f}'


def csv_bytes(fields, rows):
    stream=io.StringIO(newline='')
    writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n')
    writer.writeheader();writer.writerows(rows)
    return stream.getvalue().encode('utf-8')


def json_bytes(value):
    return (json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode('utf-8')


def raw_variant(name):
    base_n, return_n, duplicate_n, issue_n, salt = VARIANTS[name]
    prefix=name[0].upper(); prices=[2599,1250,3995,1899,1450,750,2199,4990]
    prices=[p+salt*(i+2)*25 for i,p in enumerate(prices)]
    names=['Exercise book','Pen pack','Refill bottle','Staple pack','Desk folder','Cleaning cloth','Cable clips','Reusable cup']
    categories=['Stationery','Stationery','Home','Stationery','Stationery','Home','Accessories','Home']
    products=[dict(zip(PRODUCT_FIELDS,[f'{prefix}-P{i+1:02d}',f'P{i+1:03d}',names[i],categories[i],money(prices[i]),'ZAR'])) for i in range(8)]
    products=[products[i] for i in [3,0,6,1,7,2,5,4]]
    dupe=dict(next(p for p in products if p['product_id']=='P002'));dupe['price_record_id']=f'{prefix}-P09';dupe['product_id']=' p002 ';dupe['unit_price']=str(Decimal(dupe['unit_price']).normalize());products.append(dupe)
    products += [dict(zip(PRODUCT_FIELDS,[f'{prefix}-P10','PX90','Unresolved item','Unresolved','12.00','ZAR'])),dict(zip(PRODUCT_FIELDS,[f'{prefix}-P11','PX90','Unresolved item','Unresolved','18.00','ZAR']))]
    rows=[]; actual={}
    def add(**overrides):
        row={'export_row_id':'','transaction_line_id':f'{prefix}-A{len(rows)+1:04d}','order_id':f'{prefix}-OA{len(rows)+1:04d}',
             'date_text':'2026-04-15','date_format_hint':'ISO','record_type':'SALE','original_transaction_line_id':'',
             'product_id':'P001','quantity':'1','unit_price':money(prices[0]),'line_amount':money(prices[0]),'currency':'ZAR'}
        row.update(overrides);rows.append(row);return row
    for i in range(base_n):
        product=i%8; quantity=(i*3+salt)%4+1; month=3 if i<base_n//2 else 4
        day=(((i%(base_n//2))//2)*3+salt)%28+1;d=date(2026,month,day)
        price=prices[product]-(100 if i%17==3 else 0)
        hint='ISO';text=d.isoformat()
        if i%7==2:hint='DMY';text=d.strftime('%d/%m/%Y')
        elif i%7==4:hint='MDY';text=d.strftime('%m/%d/%Y')
        explicit_price='' if i%5==0 and price==prices[product] else money(price)
        row=add(transaction_line_id=f'{prefix}-S{i+1:04d}',order_id=f'{prefix}-O{i//2+1:04d}',date_text=text,date_format_hint=hint,
                product_id=f'P{product+1:03d}',quantity=str(quantity),unit_price=explicit_price,line_amount='' if i%7==0 else money(quantity*price))
        actual[row['transaction_line_id']]={'row':row,'price':price,'quantity':quantity,'date':d}
    for i in range(return_n):
        original=actual[f'{prefix}-S{(i*7+3)%base_n+1:04d}'];quantity=1 if i%2==0 else original['quantity']
        add(transaction_line_id=f'{prefix}-R{i+1:04d}',order_id=f'{prefix}-OR{i+1:04d}',record_type='RETURN',
            original_transaction_line_id=original['row']['transaction_line_id'],product_id=original['row']['product_id'],
            date_text='2026-04-30',quantity=str(quantity),unit_price=money(original['price']),line_amount='' if i%3==0 else money(quantity*original['price']))
    issues=[]
    def issue(code,**overrides):
        values={'transaction_line_id':f'{prefix}-X{len(issues)+1:04d}','order_id':f'{prefix}-OX{len(issues)+1:04d}'};values.update(overrides);row=add(**values);issues.append((code,row));return row
    issue('unknown_product',product_id='PX99',unit_price='',line_amount='')
    issue('conflicting_lookup_key',product_id='PX90',unit_price='12.00',line_amount='12.00')
    issue('ambiguous_date',date_text='04/03/2026',date_format_hint='')
    issue('amount_mismatch',quantity='2',line_amount=money(prices[0]+1))
    if issue_n>4:
        issue('invalid_quantity',quantity='2.0',line_amount=money(2*prices[0]))
        issue('unsupported_currency',currency='USD')
        issue('outside_window',date_text='2026-05-01')
        prior=issue('valid_prior_original',date_text='2026-02-28',quantity='2',line_amount=money(2*prices[0]))
        issue('valid_return_from_prior_month',record_type='RETURN',original_transaction_line_id=prior['transaction_line_id'],date_text='2026-03-05')
        original=actual[f'{prefix}-S0002']
        issue('return_before_sale',record_type='RETURN',original_transaction_line_id=f'{prefix}-S0002',product_id=original['row']['product_id'],date_text='2026-02-01',unit_price=money(original['price']),line_amount=money(original['price']))
        original=actual[f'{prefix}-S0001']
        for n in range(2):issue('over_return',record_type='RETURN',original_transaction_line_id=f'{prefix}-S0001',product_id=original['row']['product_id'],quantity=str(original['quantity']),unit_price=money(original['price']),line_amount=money(original['quantity']*original['price']))
        conflicted=issue('conflicting_transaction_key',quantity='1')
        issue('conflicting_transaction_key',transaction_line_id=conflicted['transaction_line_id'],quantity='2',line_amount=money(2*prices[0]))
        issue('unambiguous_numeric_date',date_text='23/03/2026',date_format_hint='')
        issue('invalid_date',date_text='31/04/2026',date_format_hint='DMY')
    if issue_n>16:
        original=actual[f'{prefix}-S0003']
        issue('return_price_mismatch',record_type='RETURN',original_transaction_line_id=f'{prefix}-S0003',product_id=original['row']['product_id'],unit_price=money(original['price']+25),line_amount=money(original['price']+25))
        issue('missing_original',record_type='RETURN',original_transaction_line_id=f'{prefix}-MISSING')
        issue('product_mismatch',record_type='RETURN',original_transaction_line_id=f'{prefix}-S0001',product_id='P008',unit_price=money(prices[7]),line_amount=money(prices[7]))
        issue('invalid_amount',line_amount='1,250.00')
    if issue_n>20:
        issue('symmetric_numeric_date',date_text='03/03/2026',date_format_hint='')
        issue('missing_transaction_key',transaction_line_id='')
        issue('invalid_price',unit_price='1e2',line_amount='100.00')
        issue('sale_has_original_reference',original_transaction_line_id=f'{prefix}-S0001')
    # Duplicate exports focus on April and change only formatting accepted by the written normalization policy.
    originals=[r for r in rows[:base_n] if actual[r['transaction_line_id']]['date'].month==4]
    for i in range(duplicate_n):
        row=dict(originals[i%len(originals)])
        if i%11==0:
            row['product_id']=' '+row['product_id'].lower()+' '
            if row['unit_price']:row['unit_price']=str(Decimal(row['unit_price']).normalize())
        rows.append(row)
    for i,row in enumerate(rows):row['export_row_id']=f'{prefix}-E{i+1:04d}'
    return rows,products,issues


def raw_artifacts():
    result={'POLICY.json':json_bytes(POLICY)}
    for name in VARIANTS:
        rows,products,_=raw_variant(name)
        result[f'raw/{name}/sales_export.csv']=csv_bytes(SALES_FIELDS,rows)
        result[f'raw/{name}/product_prices.csv']=csv_bytes(PRODUCT_FIELDS,products)
    return result


def write_files(files,check=False):
    changed=[]
    for relative,data in files.items():
        path=PACK/relative
        if path.exists() and path.read_bytes()==data:continue
        changed.append(relative)
        if check:continue
        if path.exists() and relative.startswith('raw/'):
            raise SystemExit('Frozen raw data differs: '+relative+'. Use a new pack version instead of rewriting raw evidence.')
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    return changed



_MONEY = re.compile(r'^[0-9]+(?:\.[0-9]{1,2})?$')
_UPPER_FIELDS = {'export_row_id','transaction_line_id','order_id','date_format_hint','record_type','original_transaction_line_id','product_id','currency'}
DECISION_FIELDS = ['export_row_id','transaction_line_id','action','reason','normalized_date','month','record_type','original_transaction_line_id','product_id','quantity','unit_price_cents','signed_amount_cents','price_origin','amount_origin','currency','duplicate_of_export_row_id']
CLEAN_FIELDS = ['transaction_line_id','export_row_id','order_id','date','month','record_type','original_transaction_line_id','product_id','product_name','category','quantity','unit_price_cents','signed_amount_cents','price_origin','amount_origin','currency']
LOOKUP_FIELDS = ['product_id','product_name','category','unit_price_cents','currency','price_record_id']


class RowIssue(ValueError):
    pass


def cents(value):
    text=str(value).strip()
    if not _MONEY.fullmatch(text):raise ValueError('Money must be positive decimal-point cents.')
    result=int(Decimal(text)*100)
    if result<=0:raise ValueError('Money must be positive.')
    return result


def normalized(row):
    return {key:(str(value).strip().upper() if key in _UPPER_FIELDS else str(value).strip()) for key,value in row.items()}


def payload(row):
    parts=[]
    for field in SALES_FIELDS:
        if field=='export_row_id':continue
        value=row[field]
        if field in {'unit_price','line_amount'} and value:
            try:value='cents:'+str(cents(value))
            except ValueError:value='invalid:'+value
        parts.append(value)
    return tuple(parts)


def event_date(text,hint):
    try:
        if re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',text):
            if hint not in {'','ISO'}:raise RowIssue('invalid_date')
            return date.fromisoformat(text)
        slash=re.fullmatch(r'([0-9]{1,2})/([0-9]{1,2})/([0-9]{4})',text)
        if not slash or hint not in {'','DMY','MDY'}:raise RowIssue('invalid_date')
        first,second,year=map(int,slash.groups())
        if first<1 or second<1:raise RowIssue('invalid_date')
        if hint=='DMY':day,month=first,second
        elif hint=='MDY':month,day=first,second
        elif first==second:day,month=first,second
        elif first>12:day,month=first,second
        elif second>12:month,day=first,second
        else:raise RowIssue('ambiguous_date')
        return date(year,month,day)
    except ValueError as error:
        if isinstance(error,RowIssue):raise
        raise RowIssue('invalid_date') from None


def resolve_products(rows):
    groups=defaultdict(list)
    for raw in rows:
        row=normalized(raw)
        row['price_record_id']=row['price_record_id'].upper()
        groups[row['product_id']].append(row)
    good={};conflicts=set()
    for key,items in groups.items():
        signatures=set()
        for row in items:
            try:price=cents(row['unit_price'])
            except ValueError:price='invalid:'+row['unit_price']
            signatures.add((row['product_name'],row['category'],price,row['currency']))
        if len(signatures)!=1:conflicts.add(key);continue
        first=min(items,key=lambda r:r['price_record_id'])
        try:price=cents(first['unit_price'])
        except ValueError:conflicts.add(key);continue
        good[key]={'product_id':key,'product_name':first['product_name'],'category':first['category'],
                   'unit_price_cents':price,'currency':first['currency'],'price_record_id':first['price_record_id']}
    return good,conflicts


def evaluate(sales,products,variant='custom'):
    """Candidate reference implementation. Independent verification is separate."""
    sales=[normalized(row) for row in sales]
    if len({r['export_row_id'] for r in sales})!=len(sales):raise ValueError('Physical export_row_id values must be unique.')
    lookup,lookup_conflicts=resolve_products(products)
    decisions={r['export_row_id']:{**{field:'' for field in DECISION_FIELDS},'export_row_id':r['export_row_id'],
               'transaction_line_id':r['transaction_line_id'],'record_type':r['record_type'],'original_transaction_line_id':r['original_transaction_line_id'],
               'product_id':r['product_id'],'currency':r['currency']} for r in sales}
    groups=defaultdict(list)
    for row in sales:
        if not row['transaction_line_id']:
            decisions[row['export_row_id']].update(action='quarantine',reason='missing_transaction_key')
        else:groups[row['transaction_line_id']].append(row)
    candidates=[]
    for key,items in groups.items():
        if len({payload(r) for r in items})>1:
            for row in items:decisions[row['export_row_id']].update(action='quarantine',reason='conflicting_transaction_key')
            continue
        first=min(items,key=lambda r:r['export_row_id']);candidates.append(first)
        for row in items:
            if row is not first:decisions[row['export_row_id']].update(action='duplicate',reason='duplicate_exact',duplicate_of_export_row_id=first['export_row_id'])
    parsed={}
    for row in candidates:
        decision=decisions[row['export_row_id']]
        try:
            if not row['order_id']:raise RowIssue('missing_order_id')
            if row['record_type'] not in {'SALE','RETURN'}:raise RowIssue('invalid_record_type')
            if row['currency']!=POLICY['currency']:raise RowIssue('unsupported_currency')
            if not re.fullmatch(r'[1-9][0-9]*',row['quantity']):raise RowIssue('invalid_quantity')
            quantity=int(row['quantity']);decision['quantity']=quantity
            if row['product_id'] in lookup_conflicts:raise RowIssue('conflicting_lookup_key')
            if row['product_id'] not in lookup:raise RowIssue('unknown_product')
            product=lookup[row['product_id']]
            if product['currency']!=row['currency']:raise RowIssue('unsupported_currency')
            day=event_date(row['date_text'],row['date_format_hint']);decision.update(normalized_date=day.isoformat(),month=day.strftime('%Y-%m'))
            if row['record_type']=='SALE' and row['original_transaction_line_id']:raise RowIssue('sale_has_original_reference')
            try:price=cents(row['unit_price']) if row['unit_price'] else product['unit_price_cents']
            except ValueError:raise RowIssue('invalid_price') from None
            decision.update(unit_price_cents=price,price_origin='transaction' if row['unit_price'] else 'product_lookup')
            try:amount=cents(row['line_amount']) if row['line_amount'] else quantity*price
            except ValueError:raise RowIssue('invalid_amount') from None
            if amount!=quantity*price:raise RowIssue('amount_mismatch')
            signed=amount if row['record_type']=='SALE' else -amount
            decision.update(signed_amount_cents=signed,amount_origin='recorded' if row['line_amount'] else 'calculated')
            parsed[row['transaction_line_id']]={'transaction_line_id':row['transaction_line_id'],'export_row_id':row['export_row_id'],
                'order_id':row['order_id'],'date':day.isoformat(),'month':day.strftime('%Y-%m'),'record_type':row['record_type'],
                'original_transaction_line_id':row['original_transaction_line_id'],'product_id':row['product_id'],'product_name':product['product_name'],
                'category':product['category'],'quantity':quantity,'unit_price_cents':price,'signed_amount_cents':signed,
                'price_origin':decision['price_origin'],'amount_origin':decision['amount_origin'],'currency':row['currency']}
        except RowIssue as error:decision.update(action='quarantine',reason=str(error))
    valid_returns=defaultdict(list)
    for key,row in parsed.items():
        if row['record_type']!='RETURN':continue
        decision=decisions[row['export_row_id']]
        original=parsed.get(row['original_transaction_line_id'])
        reason=None
        if not row['original_transaction_line_id']:reason='return_missing_original'
        elif original is None or original['record_type']!='SALE':reason='return_original_not_valid_sale'
        elif row['product_id']!=original['product_id'] or row['currency']!=original['currency']:reason='return_product_currency_mismatch'
        elif row['date']<original['date']:reason='return_before_sale'
        elif row['unit_price_cents']!=original['unit_price_cents']:reason='return_price_mismatch'
        if reason:decision.update(action='quarantine',reason=reason)
        else:valid_returns[row['original_transaction_line_id']].append(row)
    for original_id,items in valid_returns.items():
        if sum(r['quantity'] for r in items)>parsed[original_id]['quantity']:
            for row in items:decisions[row['export_row_id']].update(action='quarantine',reason='cumulative_returns_exceed_sale')
    cleaned=[]
    for row in parsed.values():
        decision=decisions[row['export_row_id']]
        if decision['action']=='quarantine':continue
        if POLICY['reporting_start']<=row['date']<=POLICY['reporting_end']:
            decision.update(action='include',reason='included');cleaned.append(row)
        else:decision.update(action='exclude',reason='out_of_window')
    # An export copy retains traceable normalized values without contributing to any KPI.
    for decision in decisions.values():
        if decision['action']=='duplicate':
            kept=decisions[decision['duplicate_of_export_row_id']]
            for field in ['normalized_date','month','quantity','unit_price_cents','signed_amount_cents','price_origin','amount_origin']:
                decision[field]=kept[field]
    cleaned.sort(key=lambda r:r['export_row_id'])
    records=sorted(decisions.values(),key=lambda r:r['export_row_id'])
    counts=Counter(r['action'] for r in records);reasons=Counter(r['reason'] for r in records)
    months={}
    for month in POLICY['months']:
        items=[r for r in cleaned if r['month']==month];sales_rows=[r for r in items if r['record_type']=='SALE'];returns=[r for r in items if r['record_type']=='RETURN']
        gross=sum(r['signed_amount_cents'] for r in sales_rows);refunds=-sum(r['signed_amount_cents'] for r in returns)
        months[month]={'sale_lines':len(sales_rows),'return_lines':len(returns),'sale_orders':len({r['order_id'] for r in sales_rows}),
                       'units_sold':sum(r['quantity'] for r in sales_rows),'units_returned':sum(r['quantity'] for r in returns),
                       'gross_sales_cents':gross,'refund_cents':refunds,'net_revenue_cents':gross-refunds}
        months[month]['net_units']=months[month]['units_sold']-months[month]['units_returned']
    first,last=[months[m]['net_revenue_cents'] for m in POLICY['months']];difference=last-first
    percent=str((Decimal(difference)*100/Decimal(first)).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)) if first else None
    metrics={'variant':variant,'policy_version':POLICY['policy_version'],'raw_rows':len(sales),'distinct_nonblank_transaction_keys':len(groups),
             'included_lines':counts['include'],'duplicate_export_rows':counts['duplicate'],'quarantined_rows':counts['quarantine'],
             'excluded_out_of_window_lines':counts['exclude'],'included_sale_lines':sum(m['sale_lines'] for m in months.values()),
             'included_return_lines':sum(m['return_lines'] for m in months.values()),'distinct_in_period_sale_orders':len({r['order_id'] for r in cleaned if r['record_type']=='SALE'}),
             'gross_sales_cents':sum(m['gross_sales_cents'] for m in months.values()),'refund_cents':sum(m['refund_cents'] for m in months.values()),
             'net_revenue_cents':sum(m['net_revenue_cents'] for m in months.values()),'net_units':sum(m['net_units'] for m in months.values()),
             'monthly_change_cents':difference,'monthly_change_percent':percent,'months':months,'reason_counts':dict(sorted(reasons.items())),
             'lookup_raw_rows':len(products),'lookup_resolved_products':len(lookup),'lookup_conflicting_product_ids':sorted(lookup_conflicts),
             'answer_basis':'Exact-cent reference derived from frozen raw files under POLICY.json; independent comparison recorded separately.'}
    assert len(records)==sum(counts.values())==len(sales)
    assert metrics['net_revenue_cents']==metrics['gross_sales_cents']-metrics['refund_cents']
    return {'cleaned':cleaned,'decisions':records,'lookup':sorted(lookup.values(),key=lambda r:r['product_id']),'metrics':metrics}


def parse_csv(data):
    return list(csv.DictReader(io.StringIO(data.decode('utf-8'))))


def solution_artifacts(raw):
    result={}
    for variant in VARIANTS:
        answer=evaluate(parse_csv(raw[f'raw/{variant}/sales_export.csv']),parse_csv(raw[f'raw/{variant}/product_prices.csv']),variant)
        base=f'solutions/{variant}/'
        result[base+'cleaned_sales.csv']=csv_bytes(CLEAN_FIELDS,answer['cleaned'])
        result[base+'decision_log.csv']=csv_bytes(DECISION_FIELDS,answer['decisions'])
        result[base+'resolved_product_lookup.csv']=csv_bytes(LOOKUP_FIELDS,answer['lookup'])
        result[base+'expected_metrics.json']=json_bytes(answer['metrics'])
    return result


SUPPORT_FILES = ['README.md','START_HERE.md','DATA_DICTIONARY.md','PROVENANCE.md','HINTS.md',
                 'templates/analysis-plan.md','templates/decision-brief.md','templates/review-rubric.md']


def extra_starter_artifacts(raw):
    return {
     'templates/decision-log.csv':csv_bytes(DECISION_FIELDS,[]),
     'flawed_attempts/draft-dashboard.md':('''# Fictional draft to diagnose — deliberately unsupported

Claim: "April sales doubled. Buy twice as much stock."

Method supplied by the fictional author: count exported rows as orders, sum entered positive line_amount values, ignore blanks, keep the first product-price match, and do not adjust for returns. No source-preservation record or row reconciliation is provided.

This is an intentionally flawed classroom attempt, not a checked numerical ratio, real customer claim or recommendation. Diagnose each error, explain the evidence needed, repair the workflow under POLICY.json and write a proportionate replacement finding. A prettier chart does not repair the underlying method.
''').encode('utf-8'),
     'flawed_attempts/broken-lookup.csv':csv_bytes(['product_id','chosen_unit_price','method','review_state'],[{'product_id':'PX90','chosen_unit_price':'12.00','method':'first raw match','review_state':'UNREVIEWED: inspect all source keys'}]),
     'flawed_attempts/partial_rows.csv':csv_bytes(SALES_FIELDS,parse_csv(raw['raw/difficult/sales_export.csv'])[:5]),
     'flawed_attempts/partial-run-log.txt':('''Synthetic failure fixture, not a real outage.
step=extract; rows_written=5; output=partial_rows.csv
step=product_lookup; status=FAILED; issue=conflicting PX90 key
network=unavailable
final_status=INCOMPLETE
Task: preserve this partial artifact, identify which work completed, rerun from bundled raw/difficult files in a fresh folder, and verify full row/action reconciliation before using a result. Do not claim the partial file is a complete dataset or resolve the conflict by taking a first match.
''').encode('utf-8')}


def narrative_solutions(files):
    result={};summary=['# Reference calculations — inspect after your attempt','',
        'Fictional-data answers under POLICY v1.0.0. Independent comparison is recorded separately. A reference key is not a learner or tool-competence award. Money below is ZAR converted from exact integer cents.','',
        '| Variant | Raw | Include | Duplicate | Quarantine | Exclude | March net | April net | Change |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for variant in VARIANTS:
        m=json.loads(files[f'solutions/{variant}/expected_metrics.json'])
        march=m['months']['2026-03']['net_revenue_cents'];april=m['months']['2026-04']['net_revenue_cents']
        summary.append(f"| {variant} | {m['raw_rows']} | {m['included_lines']} | {m['duplicate_export_rows']} | {m['quarantined_rows']} | {m['excluded_out_of_window_lines']} | {money(march)} | {money(april)} | {m['monthly_change_percent']}% |")
        text=f'''# Reference brief — {variant}

This is a demonstration using fictional Luma Corner Shop records, not a real business recommendation or learner submission.

Question: did accepted net sales activity increase from March to April 2026? The unit is one transaction line; sale orders are separate. Currency is ZAR. Events follow the declared source, date, duplicate, price, amount and return policy.

The {m['raw_rows']} source rows reconcile to {m['included_lines']} included events, {m['duplicate_export_rows']} duplicate exports, {m['quarantined_rows']} unresolved rows and {m['excluded_out_of_window_lines']} otherwise valid out-of-window events. Gross accepted sales {money(m['gross_sales_cents'])} minus refunds {money(m['refund_cents'])} give {money(m['net_revenue_cents'])} net activity. March net is {money(march)}; April net is {money(april)}. Change is {money(m['monthly_change_cents'])}, or {m['monthly_change_percent']}% using March net as denominator.

This accepted subset does not support increased April net activity. Duplicate exports, unsigned credits and unresolved records need attention before treating a draft dashboard as evidence. decision_log.csv, cleaned_sales.csv and the monthly sums make this narrower result inspectable.

Recommendation: preserve source, repair the export/join process and request evidence for the unresolved rows before generalizing. Do not choose an arbitrary product price or date to make the table look complete.

Limitations: quarantined values are unresolved, not zero. The export is a closed classroom snapshot and may lack an original needed by a return. Event activity is not profit, audited revenue, real demand or evidence that a promotion caused a result. A changed decision rule needs an explicit version and new reconciliation.

Reproduction: apply POLICY.json to raw/{variant}/sales_export.csv and product_prices.csv, retain all source decisions, and sum accepted signed integer cents by event month. Review formulas/code and judgments as well as totals. No substantive human or learner usability review is claimed by this reference brief.
'''
        result[f'solutions/{variant}/worked_brief.md']=text.encode('utf-8')
    summary.extend(['', 'decision_log.csv accounts for every raw row; cleaned_sales.csv contains accepted events only. resolved_product_lookup.csv includes coherent unique keys, never an arbitrary first match. expected_metrics.json separates counts, orders, units, money and per-reason dispositions.', '',
      'The draft-dashboard claim in flawed_attempts/ is deliberately unsupported, not an asserted doubling ratio. Its row-count/unsigned-sum method differs from the declared net KPI. Repair duplicates, nonunique lookups, signs and unresolved inputs before interpreting.', '',
      'Partial-run repair: preserve the five-row partial output as incomplete, then rerun all difficult raw records from scratch. Use the closed local snapshot, policy and source hashes; internet and an invented replacement price are unnecessary.'])
    result['solutions/answer_key.md']=('\n'.join(summary)+'\n').encode('utf-8');return result


def all_artifacts():
    result=raw_artifacts()
    result.update({name:(PACK/name).read_bytes() for name in SUPPORT_FILES})
    result.update(extra_starter_artifacts(result));result.update(solution_artifacts(result));result.update(narrative_solutions(result))
    manifest={'pack_id':POLICY['pack_id'],'policy_version':POLICY['policy_version'],'variants':list(VARIANTS),
      'starter_files':sorted([name for name in result if not name.startswith('solutions/')]+['MANIFEST.json']),
      'solution_files':sorted(name for name in result if name.startswith('solutions/')),
      'raw_sha256':{name:hashlib.sha256(data).hexdigest() for name,data in sorted(result.items()) if name.startswith('raw/')},
      'files':{name:{'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)} for name,data in sorted(result.items())},
      'generation':'Deterministic standard-library raw/reference build; instructional Markdown is source. Manifest omits its own hash to avoid circularity. Raw bytes cannot be overwritten by --write.',
      'review_boundary':'Independent calculation comparison, spreadsheet-engine execution and learner usability review are recorded separately; a generated key alone does not establish them.'}
    result['MANIFEST.json']=json_bytes(manifest)
    if sum(map(len,result.values()))>1_000_000:raise ValueError('Case pack exceeds 1MB budget.')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--write-raw',action='store_true');parser.add_argument('--write',action='store_true');parser.add_argument('--check',action='store_true');args=parser.parse_args()
    files=raw_artifacts() if args.write_raw else all_artifacts()
    changes=write_files(files,check=not(args.write_raw or args.write))
    if changes and not(args.write_raw or args.write):raise SystemExit('Case-pack drift: '+', '.join(changes))
    print('SHOP CASE '+('WRITTEN' if args.write_raw or args.write else 'CHECKED')+': '+str(len(files))+' files, '+str(sum(map(len,files.values())))+' bytes')


if __name__=='__main__':
    main()
