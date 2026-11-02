"""Hand-calculated SQL failure fixtures and separate raw-only reconciliation."""
import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
PACK=ROOT/'content/case-packs/sql-join-v1'

def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
RUNNER=module('sql_loader_under_test',PACK/'tools/run_sql.py')
CHECKER=module('sql_raw_checker',ROOT/'scripts/check_sql_case.py')
SQL=(PACK/'solutions/reconcile.sql').read_text(encoding='utf-8')

class SqlCardinalityTests(unittest.TestCase):
 def order(self,**changes):return {'order_line_id':'L1','order_id':'O1','ordered_on':'2026-04-01','product_id':'P001','currency':'ZAR','quantity':'2',**changes}
 def price(self,**changes):return {'history_row_id':'H1','product_id':'P001','currency':'ZAR','valid_from':'2026-04-01','valid_to':'2026-05-01','unit_price_cents':'1200',**changes}
 def evaluate(self,orders=None,prices=None):
  orders=orders if orders is not None else [self.order()];prices=prices if prices is not None else [self.price()]
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);raw=root/'raw/worked';raw.mkdir(parents=True)
   for name,rows,fields in [('orders.csv',orders,RUNNER.ORDER_FIELDS),('price_history.csv',prices,RUNNER.PRICE_FIELDS)]:
    with (raw/name).open('w',encoding='utf-8',newline='') as stream:
     w=csv.DictWriter(stream,fieldnames=fields);w.writeheader();w.writerows(rows)
   _,result=RUNNER.query(root,'worked',SQL)
  separate,_=CHECKER.solve(orders,prices);self.assertEqual(result,separate)
  return result
 def test_worked_hand_total_and_boundary_rows(self):
  _,rows=RUNNER.query(PACK,'worked',SQL);self.assertEqual([r['catalogue_value_cents'] for r in rows],[2000,1200,2100,700]);self.assertEqual(sum(r['catalogue_value_cents'] for r in rows),6000)
 def test_hundred_lines_really_fan_out_to_six_hundred(self):
  db=RUNNER.connect(PACK,'guided')
  try:self.assertEqual(db.execute('SELECT COUNT(*) FROM orders').fetchone()[0],100);self.assertEqual(db.execute('SELECT COUNT(*) FROM orders o JOIN price_history p ON o.product_id=p.product_id').fetchone()[0],600)
  finally:db.close()
 def test_effective_start_is_inclusive(self):self.assertEqual(self.evaluate()[0]['catalogue_value_cents'],2400)
 def test_effective_end_is_exclusive(self):self.assertEqual(self.evaluate([self.order(ordered_on='2026-05-01')])[0]['candidate_count'],0)
 def test_old_price_is_used_before_transition(self):
  p=[self.price(history_row_id='old',valid_from='2026-01-01',valid_to='2026-04-01',unit_price_cents='1000'),self.price()]
  self.assertEqual(self.evaluate([self.order(ordered_on='2026-03-31')],p)[0]['catalogue_value_cents'],2000)
 def test_identical_history_copy_can_collapse(self):self.assertEqual(self.evaluate(prices=[self.price(),self.price(history_row_id='H2')])[0]['candidate_count'],1)
 def test_conflicting_prices_are_quarantined(self):self.assertEqual(self.evaluate(prices=[self.price(),self.price(history_row_id='H2',unit_price_cents='1400')])[0]['disposition'],'overlap_history')
 def test_overlapping_intervals_with_equal_prices_are_ambiguous(self):self.assertEqual(self.evaluate(prices=[self.price(),self.price(history_row_id='H2',valid_from='2026-03-01')])[0]['disposition'],'overlap_history')
 def test_null_price_is_not_dropped_before_counting_candidates(self):self.assertEqual(self.evaluate(prices=[self.price(),self.price(history_row_id='H2',unit_price_cents='')])[0]['disposition'],'overlap_history')
 def test_missing_price_is_unsupported(self):self.assertEqual(self.evaluate(prices=[self.price(unit_price_cents='')])[0]['disposition'],'unsupported_price')
 def test_zero_price_is_unsupported_under_this_policy(self):self.assertEqual(self.evaluate(prices=[self.price(unit_price_cents='0')])[0]['disposition'],'unsupported_price')
 def test_invalid_calendar_interval_blocks_key(self):self.assertEqual(self.evaluate(prices=[self.price(),self.price(history_row_id='H2',valid_from='2026-02-30')])[0]['disposition'],'blocked_history')
 def test_reversed_interval_blocks_key(self):self.assertEqual(self.evaluate(prices=[self.price(valid_from='2026-06-01')])[0]['disposition'],'blocked_history')
 def test_price_for_other_currency_cannot_match(self):self.assertEqual(self.evaluate(prices=[self.price(currency='USD')])[0]['disposition'],'unmatched_history')
 def test_unknown_product_is_not_discarded(self):
  row=self.evaluate([self.order(product_id='P999')])[0];self.assertEqual(row['disposition'],'unmatched_history');self.assertIsNone(row['catalogue_value_cents'])
 def test_ambiguous_order_date_is_invalid(self):self.assertEqual(self.evaluate([self.order(ordered_on='04/05/2026')])[0]['disposition'],'invalid_order')
 def test_zero_quantity_is_invalid(self):self.assertEqual(self.evaluate([self.order(quantity='0')])[0]['disposition'],'invalid_order')
 def test_unsupported_numeric_form_is_invalid(self):self.assertEqual(self.evaluate([self.order(quantity='02')])[0]['disposition'],'invalid_order')
 def test_report_window_ends_before_may(self):self.assertEqual(self.evaluate([self.order(ordered_on='2026-05-01')])[0]['disposition'],'outside_window')
 def test_report_window_begins_in_march(self):self.assertEqual(self.evaluate([self.order(ordered_on='2026-02-28')])[0]['disposition'],'outside_window')
 def test_open_ended_history_is_supported(self):self.assertEqual(self.evaluate(prices=[self.price(valid_to='')])[0]['catalogue_value_cents'],2400)
 def test_order_count_and_line_count_are_distinct(self):
  rows=self.evaluate([self.order(),self.order(order_line_id='L2')]);self.assertEqual(len(rows),2);self.assertEqual(len({r['order_id'] for r in rows}),1)
 def test_sum_distinct_would_lose_legitimate_equal_amounts(self):
  rows=self.evaluate([self.order(),self.order(order_line_id='L2',order_id='O2')]);self.assertEqual(sum(r['catalogue_value_cents'] for r in rows),4800);self.assertEqual(sum({r['catalogue_value_cents'] for r in rows}),2400)
 def test_difficult_currencies_are_reported_separately(self):
  _,rows=RUNNER.query(PACK,'difficult',SQL);currencies={r['currency'] for r in rows if r['disposition']=='include'};self.assertEqual(currencies,{'ZAR','USD'})
 def test_independent_raw_only_computation_matches_every_line(self):
  result=CHECKER.check(PACK);self.assertEqual(result['order_lines_compared'],249);self.assertEqual(result['price_rows_compared'],130);self.assertEqual(result['differences'],0)

 def test_running_window_matches_hand_calculation_and_currency_partitions(self):
  _,worked=RUNNER.query(PACK,'worked',(PACK/'solutions/running_values.sql').read_text())
  self.assertEqual([r['running_currency_cents'] for r in worked],[2000,3200,5300,6000])
  _,hard=RUNNER.query(PACK,'difficult',(PACK/'solutions/running_values.sql').read_text())
  final={}
  for row in hard:final[row['currency']]=row['running_currency_cents']
  self.assertEqual(final,{'ZAR':139498,'USD':3125})
 def test_interpreter_cache_does_not_change_curriculum_version(self):
  from backend.cloud_snapshot import curriculum_digest
  with tempfile.TemporaryDirectory() as folder:
   content=Path(folder);(content/'lesson.md').write_text('Versioned teaching')
   before=curriculum_digest(content);(content/'__pycache__').mkdir();(content/'__pycache__/tool.cpython-314.pyc').write_bytes(b'local interpreter cache')
   self.assertEqual(curriculum_digest(content),before)
   (content/'lesson.md').write_text('Changed versioned teaching');self.assertNotEqual(curriculum_digest(content),before)

if __name__=='__main__':unittest.main()
