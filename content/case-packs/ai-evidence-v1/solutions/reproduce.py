"""Bounded supplied-fact and modeled-arithmetic reproduction. No AI calls."""
import argparse
import csv
from datetime import date
from decimal import Decimal,ROUND_HALF_UP
import json
from pathlib import Path

FIELDS=['sku','title','title_status','price_status','unit_price_cents','currency','source_refs']
VARIANTS=('worked','guided','independent','difficult')


def read(path):
    with path.open(encoding='utf-8',newline='') as stream:return list(csv.DictReader(stream))


def exact_day(value):
    try:
        parsed=date.fromisoformat(value)
        return parsed if parsed.isoformat()==value else None
    except ValueError:return None


def cents(value):
    return int(value) if value.isascii() and value.isdigit() and not value.startswith('0') and 0<int(value)<=10000000 else None


def grounded_rows(folder):
    brief=json.loads((folder/'brief.json').read_text());when=exact_day(brief['as_of']);facts=read(folder/'product_facts.csv');prices=read(folder/'approved_prices.csv');rows=[]
    for sku in brief['requested_skus']:
        f=[r for r in facts if r['sku']==sku];p=[r for r in prices if r['sku']==sku];names={r['approved_title'] for r in f if r['approved_title'].strip()};refs=sorted([r['fact_id'] for r in f]+[r['price_id'] for r in p])
        invalid=any(not exact_day(r['valid_from']) or not exact_day(r['valid_to']) or exact_day(r['valid_from'])>=exact_day(r['valid_to']) for r in p)
        active=[r for r in p if exact_day(r['valid_from']) and exact_day(r['valid_to']) and exact_day(r['valid_from'])<=when<exact_day(r['valid_to'])]
        values={(r['unit_price_cents'],r['currency']) for r in active}
        if invalid:status='invalid_approved_record'
        elif not active:status='missing_or_expired'
        elif len(values)>1:status='conflicting_approved'
        elif cents(active[0]['unit_price_cents']) is None or active[0]['currency'] not in {'ZAR','USD'}:status='unsupported_price'
        else:status='priced'
        ok=status=='priced'
        rows.append({'sku':sku,'title':next(iter(names)) if len(names)==1 else '', 'title_status':'supported' if len(names)==1 else 'missing_title' if not names else 'title_conflict', 'price_status':status,'unit_price_cents':cents(active[0]['unit_price_cents']) if ok else None,'currency':active[0]['currency'] if ok else '', 'source_refs':';'.join(refs)})
    return rows


def rounded(value):return int(Decimal(value).quantize(Decimal('1'),rounding=ROUND_HALF_UP))


def economics(raw):
    s=raw['service'];p=raw['product']
    for values,keys in [(s,['modeled_fee_cents','refund_cents','direct_cost_cents','hour_value_cents']),(p,['unit_price_cents','sales_units','refund_units','fee_basis_points','processing_per_sale_cents','fixed_cost_cents','hour_value_cents'])]:
        if any(type(values[k]) is not int or values[k]<0 for k in keys):raise ValueError('Use nonnegative integer cents/counts/basis points.')
    for values,keys in [(s,['work_hours']),(p,['creation_hours','support_hours'])]:
        for key in keys:
            value=Decimal(values[key])
            if not value.is_finite() or not 0<=value<=10000:raise ValueError('Hours must be finite and nonnegative.')
    if s['refund_cents']>s['modeled_fee_cents'] or p['fee_basis_points']>10000:raise ValueError('Unsupported refund or fee rate.')
    if not 0<=p['refund_units']<=p['sales_units']:raise ValueError('Refund units exceed modeled sales.')
    service_revenue=s['modeled_fee_cents']-s['refund_cents'];service_cash=service_revenue-s['direct_cost_cents'];service_time=rounded(Decimal(s['work_hours'])*s['hour_value_cents'])
    gross=p['unit_price_cents']*p['sales_units'];refunds=p['unit_price_cents']*p['refund_units'];fee=rounded(Decimal(gross)*p['fee_basis_points']/10000);processing=p['sales_units']*p['processing_per_sale_cents'];cash=gross-refunds-fee-processing-p['fixed_cost_cents'];time=rounded((Decimal(p['creation_hours'])+Decimal(p['support_hours']))*p['hour_value_cents'])
    return {'service':{'modeled_net_revenue_cents':service_revenue,'cash_remainder_before_omitted_costs_cents':service_cash,'modeled_labor_value_cents':service_time,'labor_adjusted_remainder_cents':service_cash-service_time},'product':{'modeled_gross_revenue_cents':gross,'modeled_refunds_cents':refunds,'modeled_net_revenue_cents':gross-refunds,'fictional_fee_on_gross_cents':fee,'processing_cents':processing,'cash_remainder_before_omitted_costs_cents':cash,'modeled_labor_value_cents':time,'labor_adjusted_remainder_cents':cash-time},'boundary':'All figures are hypothetical ZAR classroom scenarios. Fee schedules are fictional; tax/other overhead may be omitted. None is observed revenue, earnings, demand or a guarantee.'}


def normal(rows):return [{k:'' if v is None else str(v) for k,v in row.items()} for row in rows]


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--pack',type=Path,default=Path(__file__).resolve().parents[1]);parser.add_argument('--compare',action='store_true');args=parser.parse_args();report={}
    for variant in VARIANTS:
        raw=args.pack/'raw'/variant;rows=grounded_rows(raw);values=economics(json.loads((raw/'brief.json').read_text())['economics'])
        if args.compare:
            assert normal(rows)==read(args.pack/'solutions'/variant/'grounded_catalogue.csv'),variant+' supplied fields'
            assert values==json.loads((args.pack/'solutions'/variant/'modeled_economics.json').read_text()),variant+' arithmetic'
        report[variant]={'requested_skus':len(rows),'supported_prices':sum(r['price_status']=='priced' for r in rows),'service_labor_adjusted_cents':values['service']['labor_adjusted_remainder_cents'],'product_labor_adjusted_cents':values['product']['labor_adjusted_remainder_cents']}
    print(json.dumps({'comparison':'passed' if args.compare else 'not requested','variants':report,'boundary':'Only supplied fields and scenario arithmetic. Written reasoning, client judgement, business quality and model reliability require separate review.'},indent=2))

if __name__=='__main__':main()
