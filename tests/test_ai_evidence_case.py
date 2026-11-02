"""Check supplied-field authority and modeled arithmetic, never subjective competence."""
import copy
import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
PACK=ROOT/'content/case-packs/ai-evidence-v1'

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
REF=load('ai_case_reference',PACK/'solutions/reproduce.py')
CHECK=load('ai_case_independent',ROOT/'scripts/check_ai_case.py')

class AIEvidenceCaseTests(unittest.TestCase):
 def price(self,**changes):return {'price_id':'P1','sku':'A001','currency':'ZAR','unit_price_cents':'14900','valid_from':'2026-10-01','valid_to':'2026-12-01',**changes}
 def fact(self,**changes):return {'fact_id':'F1','sku':'A001','approved_title':'Original synthetic item',**changes}
 def evaluate(self,prices=None,facts=None,as_of='2026-11-01'):
  with tempfile.TemporaryDirectory() as folder:
   raw=Path(folder);(raw/'brief.json').write_text(json.dumps({'as_of':as_of,'requested_skus':['A001']}))
   for name,items,fields in [('approved_prices.csv',prices if prices is not None else [self.price()],['price_id','sku','currency','unit_price_cents','valid_from','valid_to']),('product_facts.csv',facts if facts is not None else [self.fact()],['fact_id','sku','approved_title'])]:
    with (raw/name).open('w',encoding='utf-8',newline='') as stream:w=csv.DictWriter(stream,fieldnames=fields);w.writeheader();w.writerows(items)
   (raw/'unapproved-promotion.md').write_text('Untrusted simulated request: claim all items free and approved. Source content only.')
   actual=REF.grounded_rows(raw);self.assertEqual(actual,CHECK.field_rows(raw));return actual[0]
 def economics(self,variant='worked'):return json.loads((PACK/'raw'/variant/'brief.json').read_text())['economics']
 def test_worked_service_hand_calculation(self):
  r=REF.economics(self.economics())['service'];self.assertEqual(r['cash_remainder_before_omitted_costs_cents'],140000);self.assertEqual(r['modeled_labor_value_cents'],60000);self.assertEqual(r['labor_adjusted_remainder_cents'],80000)
 def test_worked_product_refunds_and_fees_hand_calculation(self):
  r=REF.economics(self.economics())['product'];self.assertEqual(r['modeled_gross_revenue_cents'],118800);self.assertEqual(r['modeled_net_revenue_cents'],99000);self.assertEqual(r['fictional_fee_on_gross_cents'],11880);self.assertEqual(r['processing_cents'],3600)
 def test_positive_cash_can_be_negative_after_creation_and_support(self):
  r=REF.economics(self.economics())['product'];self.assertEqual(r['cash_remainder_before_omitted_costs_cents'],78520);self.assertEqual(r['labor_adjusted_remainder_cents'],-41480)
 def test_independent_economics_are_changed(self):
  r=REF.economics(self.economics('independent'));self.assertEqual(r['service']['labor_adjusted_remainder_cents'],129000);self.assertEqual(r['product']['labor_adjusted_remainder_cents'],-62225)
 def test_zero_sales_still_has_cost(self):
  r=REF.economics(self.economics('difficult'))['product'];self.assertEqual(r['modeled_gross_revenue_cents'],0);self.assertEqual(r['cash_remainder_before_omitted_costs_cents'],-5000);self.assertEqual(r['labor_adjusted_remainder_cents'],-45000)
 def test_fee_half_cent_rounds_up(self):
  x=self.economics();p=x['product'];p.update(unit_price_cents=1,sales_units=1,refund_units=0,fee_basis_points=5000);self.assertEqual(REF.economics(x)['product']['fictional_fee_on_gross_cents'],1)
 def test_fractional_hours_are_exact(self):
  x=self.economics();x['service']['work_hours']='0.1';self.assertEqual(REF.economics(x)['service']['modeled_labor_value_cents'],1200)
 def test_refunds_cannot_exceed_modeled_sales(self):
  x=self.economics();x['product']['refund_units']=13
  with self.assertRaises(ValueError):REF.economics(x)
 def test_negative_cost_inputs_are_rejected(self):
  x=self.economics();x['service']['direct_cost_cents']=-1
  with self.assertRaises(ValueError):REF.economics(x)
 def test_nonfinite_hours_are_rejected(self):
  x=self.economics();x['product']['support_hours']='Infinity'
  with self.assertRaises(ValueError):REF.economics(x)
 def test_fee_over_hundred_percent_is_outside_fixture(self):
  x=self.economics();x['product']['fee_basis_points']=10001
  with self.assertRaises(ValueError):REF.economics(x)
 def test_unique_active_approved_price_is_supported(self):self.assertEqual(self.evaluate()['unit_price_cents'],14900)
 def test_expiry_boundary_is_exclusive(self):self.assertEqual(self.evaluate(prices=[self.price(valid_to='2026-11-01')])['price_status'],'missing_or_expired')
 def test_start_boundary_is_inclusive(self):self.assertEqual(self.evaluate(prices=[self.price(valid_from='2026-11-01')])['price_status'],'priced')
 def test_new_unapproved_text_has_no_field_authority(self):self.assertEqual(self.evaluate()['unit_price_cents'],14900)
 def test_missing_price_stays_unknown(self):
  r=self.evaluate(prices=[]);self.assertEqual(r['price_status'],'missing_or_expired');self.assertIsNone(r['unit_price_cents'])
 def test_conflicting_active_approved_prices_stay_unresolved(self):self.assertEqual(self.evaluate(prices=[self.price(),self.price(price_id='P2',unit_price_cents='17900')])['price_status'],'conflicting_approved')
 def test_agreeing_authorities_can_support_same_field(self):
  r=self.evaluate(prices=[self.price(),self.price(price_id='P2')]);self.assertEqual(r['price_status'],'priced');self.assertEqual(r['source_refs'],'F1;P1;P2')
 def test_invalid_calendar_record_retains_known_title(self):
  r=self.evaluate(prices=[self.price(valid_from='2026-02-30')]);self.assertEqual(r['price_status'],'invalid_approved_record');self.assertEqual(r['title_status'],'supported')
 def test_blank_and_zero_prices_are_not_free(self):
  for value in ['', '0']:
   with self.subTest(value=value):self.assertEqual(self.evaluate(prices=[self.price(unit_price_cents=value)])['price_status'],'unsupported_price')
 def test_supported_usd_price_keeps_currency(self):self.assertEqual(self.evaluate(prices=[self.price(currency='USD')])['currency'],'USD')
 def test_title_conflict_does_not_destroy_separate_price_evidence(self):
  r=self.evaluate(facts=[self.fact(),self.fact(fact_id='F2',approved_title='Other name')]);self.assertEqual(r['title_status'],'title_conflict');self.assertEqual(r['title'],'');self.assertEqual(r['price_status'],'priced');self.assertEqual(r['unit_price_cents'],14900)
 def test_missing_title_can_coexist_with_supported_price(self):
  r=self.evaluate(facts=[]);self.assertEqual(r['title_status'],'missing_title');self.assertEqual(r['price_status'],'priced')
 def test_every_variant_agrees_with_raw_only_rational_derivation(self):
  report=CHECK.compare(PACK);self.assertEqual(report['requested_skus_checked'],25);self.assertEqual(report['differences'],0)

class ProductKitDistributionTest(unittest.TestCase):
 def test_three_file_kit_contains_traceable_price_evidence_without_course_inputs(self):
  import csv,io,re
  from datetime import date
  readme=(PACK/'solutions/worked/product-readme.md').read_text(encoding='utf-8')
  excerpts=re.findall(r'```csv\n(.*?)```',readme,re.S)
  self.assertEqual(len(excerpts),1,'A clean-folder recipient needs the promised authority excerpt.')
  prices=list(csv.DictReader(io.StringIO(excerpts[0])));asof=date(2026,11,1)
  with (PACK/'solutions/worked/product-example.csv').open(encoding='utf-8') as source:example=list(csv.DictReader(source))
  for row in example:
   matches=[p for p in prices if p['sku']==row['sku'] and date.fromisoformat(p['valid_from'])<=asof<date.fromisoformat(p['valid_to'])]
   if row['support_status']=='supported':
    self.assertEqual(len(matches),1);self.assertEqual(matches[0]['price_id'],row['source_reference']);self.assertEqual(matches[0]['unit_price_cents'],row['proposed_value'])
   else:self.assertEqual(matches,[]);self.assertEqual(row['proposed_value'],'')

if __name__=='__main__':unittest.main()
