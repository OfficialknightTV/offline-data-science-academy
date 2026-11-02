"""Policy edge checks for a frozen fictional dataset; no learner database is used."""
from datetime import date
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import build_shop_case as case


def sale(**changes):
    row={'export_row_id':'E1','transaction_line_id':'S1','order_id':'O1','date_text':'2026-03-01',
         'date_format_hint':'ISO','record_type':'SALE','original_transaction_line_id':'','product_id':'P001',
         'quantity':'2','unit_price':'1.25','line_amount':'2.50','currency':'ZAR'}
    row.update(changes)
    return row


def product(**changes):
    row={'price_record_id':'P1','product_id':'P001','product_name':'Fictional item','category':'Teaching',
         'unit_price':'1.25','currency':'ZAR'}
    row.update(changes)
    return row


def refund(**changes):
    row=sale(export_row_id='E2',transaction_line_id='R1',order_id='OR1',date_text='2026-04-01',
             record_type='RETURN',original_transaction_line_id='S1',quantity='1',line_amount='1.25')
    row.update(changes)
    return row


class FrozenShopCaseTests(unittest.TestCase):
    def test_generated_reference_bytes_and_budget_are_stable(self):
        files=case.all_artifacts()
        self.assertLess(sum(map(len,files.values())),1_000_000)
        for name,data in files.items():
            with self.subTest(name=name):
                self.assertEqual((case.PACK/name).read_bytes(),data)

    def test_manifest_keeps_answers_out_of_starter_and_pins_raw(self):
        manifest=json.loads((case.PACK/'MANIFEST.json').read_text(encoding='utf-8'))
        self.assertIn('MANIFEST.json',manifest['starter_files'])
        self.assertFalse(any(name.startswith('solutions/') for name in manifest['starter_files']))
        self.assertTrue(all(name.startswith('solutions/') for name in manifest['solution_files']))
        self.assertEqual(len(manifest['raw_sha256']),8)
        for name,digest in manifest['raw_sha256'].items():
            self.assertEqual(hashlib.sha256((case.PACK/name).read_bytes()).hexdigest(),digest)

    def test_writer_refuses_to_replace_frozen_raw(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(case,'PACK',Path(folder)):
            case.write_files({'raw/custom/source.csv':b'original\n'})
            with self.assertRaisesRegex(SystemExit,'Frozen raw'):
                case.write_files({'raw/custom/source.csv':b'replacement\n'})
            self.assertEqual((case.PACK/'raw/custom/source.csv').read_bytes(),b'original\n')
            case.write_files({'raw/custom/source.csv':b'proposed\n'},check=True)
            self.assertEqual((case.PACK/'raw/custom/source.csv').read_bytes(),b'original\n')

    def test_duplicate_business_payload_normalizes_ids_and_exact_money(self):
        rows=[sale(export_row_id='E2',product_id=' p001 ',unit_price='01.25',line_amount='02.5'),sale()]
        answer=case.evaluate(rows,[product()])
        self.assertEqual(answer['metrics']['included_lines'],1)
        self.assertEqual(answer['metrics']['duplicate_export_rows'],1)
        self.assertEqual(answer['metrics']['net_revenue_cents'],250)
        self.assertEqual(answer['cleaned'][0]['export_row_id'],'E1')

    def test_conflicting_business_key_quarantines_every_export_copy(self):
        rows=[sale(),sale(export_row_id='E2',quantity='3',line_amount='3.75'),sale(export_row_id='E3')]
        answer=case.evaluate(rows,[product()])
        self.assertEqual(answer['metrics']['quarantined_rows'],3)
        self.assertEqual(answer['metrics']['duplicate_export_rows'],0)
        self.assertEqual(answer['cleaned'],[])
        self.assertTrue(all(r['reason']=='conflicting_transaction_key' for r in answer['decisions']))

    def test_dates_use_metadata_and_reject_impossible_or_ambiguous_input(self):
        self.assertEqual(case.event_date('04/03/2026','DMY'),date(2026,3,4))
        self.assertEqual(case.event_date('04/03/2026','MDY'),date(2026,4,3))
        self.assertEqual(case.event_date('23/03/2026',''),date(2026,3,23))
        self.assertEqual(case.event_date('03/03/2026',''),date(2026,3,3))
        with self.assertRaisesRegex(case.RowIssue,'ambiguous_date'):
            case.event_date('04/03/2026','')
        for text,hint in [('31/04/2026','DMY'),('0/2/2026',''),('2026-03-01','MDY')]:
            with self.subTest(text=text),self.assertRaisesRegex(case.RowIssue,'invalid_date'):
                case.event_date(text,hint)

    def test_over_returns_reject_entire_group_before_window_exclusion(self):
        rows=[sale(),refund(quantity='2',line_amount='2.50'),refund(export_row_id='E3',transaction_line_id='R2',date_text='2026-05-01')]
        answer=case.evaluate(rows,[product()])
        self.assertEqual(answer['metrics']['included_lines'],1)
        self.assertEqual(answer['metrics']['quarantined_rows'],2)
        self.assertEqual(answer['metrics']['excluded_out_of_window_lines'],0)
        self.assertEqual(answer['metrics']['net_revenue_cents'],250)
        self.assertEqual(answer['metrics']['reason_counts']['cumulative_returns_exceed_sale'],2)

    def test_out_of_window_original_can_support_in_window_refund(self):
        answer=case.evaluate([sale(date_text='2026-02-28'),refund()],[product()])
        self.assertEqual(answer['metrics']['included_lines'],1)
        self.assertEqual(answer['metrics']['excluded_out_of_window_lines'],1)
        self.assertEqual(answer['metrics']['net_revenue_cents'],-125)
        self.assertIsNone(answer['metrics']['monthly_change_percent'])

    def test_promotion_price_and_missing_return_price_have_explicit_boundary(self):
        original=sale(unit_price='1.00',line_amount='2.00')
        unresolved=case.evaluate([original,refund(unit_price='')],[product()])
        self.assertEqual(unresolved['metrics']['net_revenue_cents'],200)
        self.assertEqual(unresolved['metrics']['reason_counts']['return_price_mismatch'],1)
        resolved=case.evaluate([original,refund(unit_price='1.00',line_amount='1.00')],[product()])
        self.assertEqual(resolved['metrics']['net_revenue_cents'],100)
        self.assertEqual(resolved['metrics']['included_return_lines'],1)

    def test_missing_amount_is_recovered_but_conflicting_amount_not_repaired(self):
        recovered=case.evaluate([sale(unit_price='',line_amount='')],[product()])
        self.assertEqual(recovered['metrics']['net_revenue_cents'],250)
        self.assertEqual(recovered['cleaned'][0]['price_origin'],'product_lookup')
        self.assertEqual(recovered['cleaned'][0]['amount_origin'],'calculated')
        rejected=case.evaluate([sale(line_amount='2.49')],[product()])
        self.assertEqual(rejected['metrics']['quarantined_rows'],1)
        self.assertEqual(rejected['metrics']['reason_counts']['amount_mismatch'],1)

    def test_conflicting_or_unknown_lookup_key_is_not_an_arbitrary_match(self):
        conflict=case.evaluate([sale()],[product(),product(price_record_id='P2',unit_price='1.50')])
        self.assertEqual(conflict['metrics']['reason_counts']['conflicting_lookup_key'],1)
        coherent=case.evaluate([sale()],[product(),product(price_record_id='P2',product_id=' p001 ',unit_price='01.25')])
        self.assertEqual(coherent['metrics']['net_revenue_cents'],250)
        unknown=case.evaluate([sale(product_id='P999')],[product()])
        self.assertEqual(unknown['metrics']['reason_counts']['unknown_product'],1)

    def test_frozen_reference_anchor_matches_independently_derived_money(self):
        # Golden values were independently derived from raw before candidate keys existed.
        anchors={'worked':(25,18,74834),'guided':(218,140,870789),
                 'independent':(214,158,950575),'difficult':(276,179,892863)}
        for variant,(raw_n,included_n,net) in anchors.items():
            rows,products,_=case.raw_variant(variant);answer=case.evaluate(rows,products,variant)
            self.assertEqual((answer['metrics']['raw_rows'],answer['metrics']['included_lines'],answer['metrics']['net_revenue_cents']),
                             (raw_n,included_n,net))


if __name__=='__main__':
    unittest.main()
