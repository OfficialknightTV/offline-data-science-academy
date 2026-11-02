"""Hand-reconciled counterexamples for the independent shop checker.

These fixtures are authored separately from the case builder and do not import
its implementation or expected results. Dataset answer comparisons are added
only after independent raw-data derivation.
"""
from datetime import date
import csv
import json
from pathlib import Path
import random
import shutil
import tempfile
import unittest

from scripts.check_shop_case import PACK, PRICE_COLUMNS, SALES_COLUMNS, cents, compare_answers, derive_variants, parsed_date, read_csv, reconcile, units

PERIOD = (date(2026, 3, 1), date(2026, 4, 30))


def price(product='P1', value='10.00', record='PRICE-1'):
    return dict(product_id=product, product_name='Fictional notebook', category='Stationery',
                unit_price=value, currency='ZAR', price_record_id=record)


def event(export='E001', line='SALE-1', **changes):
    row = dict(export_row_id=export, transaction_line_id=line, order_id='ORDER-1',
               date_text='2026-03-10', date_format_hint='ISO', record_type='SALE',
               original_transaction_line_id='', product_id='P1', quantity='2',
               unit_price='10.00', line_amount='20.00', currency='ZAR')
    row.update(changes)
    return row


def run(rows, prices=None):
    return reconcile(rows, [price()] if prices is None else prices, *PERIOD)


class IndependentShopCounterexamples(unittest.TestCase):
    def test_one_sale_and_one_return_have_signed_net_not_unsigned_sum(self):
        rows = [event(), event('E002', 'RETURN-1', record_type='RETURN',
                original_transaction_line_id='SALE-1', quantity='1', line_amount='10.00', date_text='2026-04-02')]
        result = run(rows)
        self.assertEqual(result['gross_sales_cents'], 2000)
        self.assertEqual(result['refunds_cents'], 1000)
        self.assertEqual(result['net_revenue_cents'], 1000)
        self.assertNotEqual(sum(cents(r['line_amount']) for r in rows), result['net_revenue_cents'])
        self.assertEqual(result['monthly']['2026-04']['net_revenue_cents'], -1000)

    def test_exact_export_copy_removed_at_business_key_not_product(self):
        first = event('E002')
        duplicate = dict(first, export_row_id='E001', unit_price='10', line_amount='20')
        legitimate = event('E003', 'SALE-2')
        result = run([first, duplicate, legitimate])
        self.assertEqual(result['included_rows'], 2)
        self.assertEqual(result['duplicate_rows_removed'], 1)
        self.assertEqual(result['net_revenue_cents'], 4000)
        self.assertEqual(result['dispositions']['E002']['status'], 'duplicate')
        self.assertEqual(result['accepted_lines'][0]['export_row_id'], 'E001')

    def test_conflicting_transaction_key_quarantines_all_payloads(self):
        result = run([event(), event('E002', quantity='3', line_amount='30.00')])
        self.assertEqual(result['quarantined_rows'], 2)
        self.assertEqual(result['included_rows'], 0)
        self.assertEqual(result['duplicate_rows_removed'], 0)

    def test_duplicate_lookup_rows_must_not_inflate_a_join(self):
        lookup = [price(record='PRICE-1'), price(record='PRICE-2')]
        rows = [event(), event('E002')]
        result = run(rows, lookup)
        naive_join_rows = sum(1 for row in rows for item in lookup if row['product_id'] == item['product_id'])
        self.assertEqual(naive_join_rows, 4)
        self.assertEqual(result['included_rows'], 1)
        self.assertEqual(result['duplicate_lookup_rows_removed'], 1)
        self.assertEqual(result['net_revenue_cents'], 2000)

    def test_conflicting_lookup_is_not_resolved_by_first_match(self):
        result = run([event()], [price(), price(value='12.00', record='PRICE-2')])
        self.assertEqual(result['conflicting_product_keys'], ['P1'])
        self.assertEqual(result['quarantined_rows'], 1)
        self.assertEqual(result['net_revenue_cents'], 0)

    def test_missing_price_and_amount_can_use_unique_documented_lookup(self):
        result = run([event(unit_price='', line_amount='')])
        self.assertEqual(result['net_revenue_cents'], 2000)
        self.assertEqual(result['accepted_lines'][0]['unit_price_cents'], 1000)

    def test_unknown_product_does_not_become_zero_or_disappear_unlogged(self):
        result = run([event(product_id='UNKNOWN')])
        self.assertEqual(result['quarantined_rows'], 1)
        self.assertEqual(result['dispositions']['E001']['reason'], 'unknown_product')

    def test_explicit_amount_must_reconcile_quantity_and_effective_price(self):
        result = run([event(line_amount='19.99')])
        self.assertEqual(result['quarantined_rows'], 1)
        self.assertEqual(result['net_revenue_cents'], 0)

    def test_date_hints_change_interpretation_and_ambiguity_is_not_guessed(self):
        self.assertEqual(parsed_date('03/04/2026', 'DMY'), date(2026, 4, 3))
        self.assertEqual(parsed_date('03/04/2026', 'MDY'), date(2026, 3, 4))
        self.assertEqual(parsed_date('13/04/2026', ''), date(2026, 4, 13))
        self.assertEqual(parsed_date('04/13/2026', ''), date(2026, 4, 13))
        self.assertEqual(parsed_date('04/04/2026', ''), date(2026, 4, 4))
        with self.assertRaisesRegex(ValueError, 'ambiguous_date'):
            parsed_date('03/04/2026', '')
        with self.assertRaises(ValueError):
            parsed_date('31/04/2026', 'DMY')

    def test_all_over_return_candidates_are_quarantined_without_order_bias(self):
        rows = [event(), event('E002', 'RETURN-1', record_type='RETURN', original_transaction_line_id='SALE-1',
                quantity='1', line_amount='10.00', date_text='2026-04-02'),
                event('E003', 'RETURN-2', record_type='RETURN', original_transaction_line_id='SALE-1',
                quantity='2', line_amount='20.00', date_text='2026-05-02')]
        forward = run(rows)
        reverse = run(list(reversed(rows)))
        self.assertEqual(forward, reverse)
        self.assertEqual(forward['quarantined_rows'], 2)
        self.assertEqual(forward['net_revenue_cents'], 2000)
        self.assertEqual(forward['out_of_period_rows'], 0)

    def test_out_of_window_sale_can_support_an_in_window_return(self):
        result = run([event(date_text='2026-02-28'), event('E002', 'RETURN-1', record_type='RETURN',
            original_transaction_line_id='SALE-1', quantity='1', line_amount='10.00', date_text='2026-03-02')])
        self.assertEqual(result['net_revenue_cents'], -1000)
        self.assertEqual(result['out_of_period_rows'], 1)
        self.assertEqual(result['included_rows'], 1)

    def test_return_before_original_and_changed_refund_price_are_individual_exceptions(self):
        result = run([event(), event('E002', 'RETURN-1', record_type='RETURN', original_transaction_line_id='SALE-1',
            quantity='1', line_amount='10.00', date_text='2026-03-09'),
            event('E003', 'RETURN-2', record_type='RETURN', original_transaction_line_id='SALE-1',
            quantity='1', unit_price='11.00', line_amount='11.00', date_text='2026-03-12')])
        self.assertEqual(result['quarantined_rows'], 2)
        self.assertEqual(result['quarantine_reasons']['return_before_sale'], 1)
        self.assertEqual(result['quarantine_reasons']['return_price_mismatch'], 1)
        self.assertEqual(result['net_revenue_cents'], 2000)

    def test_units_and_money_are_validated_without_floating_point_rounding(self):
        self.assertEqual(cents('0.29'), 29)
        self.assertEqual(cents('12.00'), 1200)
        self.assertEqual(units('2'), 2)
        for value in ('-1.00', 'NaN', 'Infinity', '0', '0.005', '12.000', '1e2', '+2.00', ''):
            with self.assertRaises(ValueError):
                cents(value)
        for value in ('02', '2.0', '-2', '0', 'a'):
            with self.assertRaises(ValueError):
                units(value)

    def test_every_physical_row_is_accounted_for_once(self):
        rows = [event(), event('E002'), event('E003', 'BAD-1', product_id='UNKNOWN'),
                event('E004', 'OLD-1', date_text='2026-02-01')]
        result = run(rows)
        self.assertEqual(result['raw_rows'], result['included_rows'] + result['duplicate_rows_removed']
                         + result['quarantined_rows'] + result['out_of_period_rows'])
        self.assertEqual(result['raw_rows'], 4)


class PublishedShopAnswerReview(unittest.TestCase):
    def test_all_published_artifacts_match_independent_raw_derivation(self):
        independently_computed = derive_variants()
        report = compare_answers(independently_computed)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['physical_rows_checked'], 733)
        self.assertEqual(report['accepted_lines_checked'], 495)

    def test_reference_total_edit_does_not_pass_unchanged_raw_evidence(self):
        calculated = derive_variants(variants=('worked',))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'pack'
            shutil.copytree(PACK / 'solutions/worked', root / 'solutions/worked')
            path = root / 'solutions/worked/expected_metrics.json'
            reference = json.loads(path.read_text(encoding='utf-8'))
            reference['net_revenue_cents'] += 1
            path.write_text(json.dumps(reference), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'net_revenue_cents'):
                compare_answers(calculated, root)

    def test_row_level_signed_amount_edit_is_detected_even_when_totals_unchanged(self):
        calculated = derive_variants(variants=('worked',))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'pack'
            shutil.copytree(PACK / 'solutions/worked', root / 'solutions/worked')
            path = root / 'solutions/worked/cleaned_sales.csv'
            with path.open(encoding='utf-8', newline='') as stream:
                reader = csv.DictReader(stream)
                fields, rows = reader.fieldnames, list(reader)
            rows[0]['signed_amount_cents'] = str(int(rows[0]['signed_amount_cents']) + 1)
            with path.open('w', encoding='utf-8', newline='') as stream:
                writer = csv.DictWriter(stream, fields)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, 'cleaned'):
                compare_answers(calculated, root)

    def test_wrong_row_disposition_cannot_hide_behind_correct_headline_totals(self):
        calculated = derive_variants(variants=('worked',))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'pack'
            shutil.copytree(PACK / 'solutions/worked', root / 'solutions/worked')
            path = root / 'solutions/worked/decision_log.csv'
            with path.open(encoding='utf-8', newline='') as stream:
                reader = csv.DictReader(stream)
                fields, rows = reader.fieldnames, list(reader)
            rows[0]['action'] = 'quarantine'
            with path.open('w', encoding='utf-8', newline='') as stream:
                writer = csv.DictWriter(stream, fields)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, rows[0]['export_row_id']):
                compare_answers(calculated, root)

    def test_source_order_changes_do_not_allocate_returns_or_change_kpi(self):
        for variant in ('worked', 'guided', 'independent', 'difficult'):
            with self.subTest(variant=variant):
                source = PACK / 'raw' / variant
                sales = read_csv(source / 'sales_export.csv', SALES_COLUMNS)
                prices = read_csv(source / 'product_prices.csv', PRICE_COLUMNS)
                original = reconcile(sales, prices, *PERIOD)
                random.Random(512).shuffle(sales)
                random.Random(913).shuffle(prices)
                self.assertEqual(reconcile(sales, prices, *PERIOD), original)

    def test_missing_return_price_does_not_invent_credit_from_original(self):
        result = run([event(), event('E002', 'RETURN-1', record_type='RETURN',
            original_transaction_line_id='SALE-1', quantity='1', unit_price='', line_amount='',
            date_text='2026-04-02')], [price(value='12.00')])
        self.assertEqual(result['net_revenue_cents'], 2000)
        self.assertEqual(result['quarantined_rows'], 1)
        self.assertEqual(result['dispositions']['E002']['reason'], 'return_price_mismatch')


if __name__ == '__main__':
    unittest.main()
