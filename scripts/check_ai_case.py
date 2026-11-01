"""Separate raw-only field derivation and rational arithmetic, not human review."""
import argparse
from collections import defaultdict
import csv
from datetime import datetime
from fractions import Fraction
import hashlib
import json
from pathlib import Path


def table(path):
    with path.open(encoding='utf-8',newline='') as stream:return list(csv.DictReader(stream))


def parsed_date(text):
    try:
        value=datetime.strptime(text,'%Y-%m-%d').date()
        return value if value.isoformat()==text else None
    except ValueError:return None


def pos_int(text):
    return int(text) if text and all(c in '0123456789' for c in text) and text[0]!='0' and int(text)<=10000000 else None


def field_rows(raw):
    brief=json.loads((raw/'brief.json').read_text());when=parsed_date(brief['as_of']);facts=defaultdict(list);prices=defaultdict(list)
    for row in table(raw/'product_facts.csv'):facts[row['sku']].append(row)
    for row in table(raw/'approved_prices.csv'):prices[row['sku']].append(row)
    result=[]
    for sku in brief['requested_skus']:
        names=set();references=[];invalid=False;current={}
        for f in facts[sku]:
            if f['approved_title'].strip():names.add(f['approved_title'])
            references.append(f['fact_id'])
        for p in prices[sku]:
            references.append(p['price_id']);start,end=parsed_date(p['valid_from']),parsed_date(p['valid_to'])
            if start is None or end is None or start>=end:invalid=True
            elif start<=when<end:current[(p['unit_price_cents'],p['currency'])]=p
        if invalid:status='invalid_approved_record'
        elif not current:status='missing_or_expired'
        elif len(current)>1:status='conflicting_approved'
        else:
            amount,currency=next(iter(current))
            status='priced' if pos_int(amount) is not None and currency in ('ZAR','USD') else 'unsupported_price'
        result.append({'sku':sku,'title':next(iter(names)) if len(names)==1 else '', 'title_status':'supported' if len(names)==1 else 'missing_title' if not names else 'title_conflict', 'price_status':status,'unit_price_cents':pos_int(amount) if status=='priced' else None,'currency':currency if status=='priced' else '', 'source_refs':';'.join(sorted(references))})
    return result


def round_nonnegative(value):
    value=Fraction(value)
    return (2*value.numerator+value.denominator)//(2*value.denominator)


def rational_economics(values):
    s,p=values['service'],values['product'];service_net=s['modeled_fee_cents']-s['refund_cents'];service_cash=service_net-s['direct_cost_cents'];service_time=round_nonnegative(Fraction(s['work_hours'])*s['hour_value_cents'])
    gross=p['unit_price_cents']*p['sales_units'];refund=p['unit_price_cents']*p['refund_units'];fees=round_nonnegative(Fraction(gross*p['fee_basis_points'],10000));processing=p['sales_units']*p['processing_per_sale_cents'];cash=gross-refund-fees-processing-p['fixed_cost_cents'];labor=round_nonnegative((Fraction(p['creation_hours'])+Fraction(p['support_hours']))*p['hour_value_cents'])
    return {'service':{'modeled_net_revenue_cents':service_net,'cash_remainder_before_omitted_costs_cents':service_cash,'modeled_labor_value_cents':service_time,'labor_adjusted_remainder_cents':service_cash-service_time},'product':{'modeled_gross_revenue_cents':gross,'modeled_refunds_cents':refund,'modeled_net_revenue_cents':gross-refund,'fictional_fee_on_gross_cents':fees,'processing_cents':processing,'cash_remainder_before_omitted_costs_cents':cash,'modeled_labor_value_cents':labor,'labor_adjusted_remainder_cents':cash-labor}}


def compare(pack):
    sealed={}
    for v in ('worked','guided','independent','difficult'):
        raw=pack/'raw'/v
        sealed[v]={'catalogue':field_rows(raw),'economics':rational_economics(json.loads((raw/'brief.json').read_text())['economics'])}
    digest=hashlib.sha256(json.dumps(sealed,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    # Candidate files are first read only after all raw derivations are sealed.
    for v,expected in sealed.items():
        normalized=[{k:'' if value is None else str(value) for k,value in row.items()} for row in expected['catalogue']]
        assert normalized==table(pack/'solutions'/v/'grounded_catalogue.csv'),v+' supplied fields'
        money=json.loads((pack/'solutions'/v/'modeled_economics.json').read_text())
        assert {k:money[k] for k in ('service','product')}==expected['economics'],v+' scenario arithmetic'
    return {'variants':4,'requested_skus_checked':sum(len(v['catalogue']) for v in sealed.values()),'service_scenarios':4,'product_scenarios':4,'differences':0,'sealed_raw_derivation_sha256':digest,'boundary':'A separate programmatic implementation using calendar parsing and exact rational arithmetic; no reference/builder imports, model call or independent human review.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--pack',type=Path,default=Path(__file__).resolve().parents[1]/'content/case-packs/ai-evidence-v1');args=parser.parse_args();print(json.dumps(compare(args.pack),indent=2))
