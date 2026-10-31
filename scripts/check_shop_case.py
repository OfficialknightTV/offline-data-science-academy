"""Independent SQLite/Decimal reconciliation of the fictional shop case.

This evaluator imports no builder or application grading code. It derives its
result from raw CSVs and the written case policy before opening answer files.
It checks bounded dataset/accounting consistency, never learner competence.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
from pathlib import Path
import re
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT if (ROOT / 'POLICY.json').is_file() else ROOT / 'content/case-packs/shop-revenue-v1'
SALES_COLUMNS = ('export_row_id', 'transaction_line_id', 'order_id', 'date_text',
                 'date_format_hint', 'record_type', 'original_transaction_line_id',
                 'product_id', 'quantity', 'unit_price', 'line_amount', 'currency')
PRICE_COLUMNS = ('price_record_id', 'product_id', 'product_name', 'category', 'unit_price', 'currency')
VARIANTS = ('worked', 'guided', 'independent', 'difficult')


def read_csv(path: Path, columns: tuple[str, ...]) -> list[dict[str, str]]:
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != columns:
            raise ValueError(f'{path.name}: schema differs from the published dictionary')
        result = []
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f'{path.name}: malformed row')
            result.append({key: value.strip() for key, value in row.items()})
    return result


def cents(value: str) -> int:
    """Exact nonnegative source currency, with no inferred rounding."""
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]{1,2})?', value):
        raise ValueError('invalid_money')
    try:
        amount = Decimal(value)
    except InvalidOperation as error:
        raise ValueError('invalid_money') from error
    if not amount.is_finite() or amount <= 0 or amount != amount.quantize(Decimal('.01')):
        raise ValueError('invalid_money')
    return int(amount * 100)


def units(value: str) -> int:
    if not re.fullmatch(r'[1-9][0-9]*', value):
        raise ValueError('invalid_quantity')
    return int(value)


def parsed_date(text: str, hint: str) -> date:
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', text):
        if hint not in ('', 'ISO'):
            raise ValueError('invalid_date')
        try:
            return date.fromisoformat(text)
        except ValueError as error:
            raise ValueError('invalid_date') from error
    match = re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4})', text)
    if not match:
        raise ValueError('invalid_date')
    first, second, year = map(int, match.groups())
    if not hint:
        if first <= 12 and second <= 12 and first != second:
            raise ValueError('ambiguous_date')
        hint = 'DMY' if first > 12 else 'MDY'
    if hint not in ('DMY', 'MDY'):
        raise ValueError('invalid_date')
    day, month = (first, second) if hint == 'DMY' else (second, first)
    try:
        return date(year, month, day)
    except ValueError as error:
        raise ValueError('invalid_date') from error


def normalized_row(row: dict[str, str]) -> dict[str, str]:
    result = {key: value.strip() for key, value in row.items()}
    for key in ('export_row_id', 'price_record_id', 'transaction_line_id', 'original_transaction_line_id', 'order_id',
                'product_id', 'currency', 'record_type', 'date_format_hint'):
        if key in result:
            result[key] = result[key].upper()
    return result


def _payload(row: dict[str, str], omit: str) -> str:
    payload = {key: value for key, value in row.items() if key != omit}
    for key in ('unit_price', 'line_amount'):
        if payload.get(key):
            try:
                payload[key] = str(cents(payload[key]))
            except ValueError:
                pass
    return json.dumps(payload, sort_keys=True, separators=(',', ':'))


def reconcile(sales: list[dict[str, str]], prices: list[dict[str, str]],
              start: date, end: date) -> dict:
    """SQL partitions keys; independent exact arithmetic validates each event."""
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    db.execute('CREATE TABLE exports (export_id TEXT, line_key TEXT, payload TEXT, body TEXT)')
    db.execute('CREATE TABLE prices (product_key TEXT, payload TEXT, body TEXT, record_id TEXT)')
    clean_sales = [normalized_row(row) for row in sales]
    clean_prices = [normalized_row(row) for row in prices]
    if len({row['export_row_id'] for row in clean_sales}) != len(clean_sales):
        raise ValueError('export_row_id must identify each physical source row uniquely')
    db.executemany('INSERT INTO exports VALUES (?,?,?,?)',
                   [(row['export_row_id'], row['transaction_line_id'],
                     _payload(row, 'export_row_id'), json.dumps(row)) for row in clean_sales])
    db.executemany('INSERT INTO prices VALUES (?,?,?,?)',
                   [(row['product_id'], _payload(row, 'price_record_id'), json.dumps(row), row['price_record_id']) for row in clean_prices])
    price_groups = list(db.execute('''SELECT product_key, COUNT(*) AS raw_rows,
        COUNT(DISTINCT payload) AS payloads, MIN(record_id) AS first_id FROM prices GROUP BY product_key'''))
    lookup = {}
    conflicting_products = set()
    duplicate_lookup_rows = 0
    for group in price_groups:
        if group['payloads'] == 1:
            lookup[group['product_key']] = json.loads(db.execute('SELECT body FROM prices WHERE product_key=? AND record_id=? LIMIT 1', (group['product_key'],group['first_id'])).fetchone()[0])
            duplicate_lookup_rows += group['raw_rows'] - 1
        else:
            conflicting_products.add(group['product_key'])
    key_groups = list(db.execute('''SELECT line_key, COUNT(*) AS raw_rows,
        COUNT(DISTINCT payload) AS payloads, MIN(export_id) AS first_id
        FROM exports GROUP BY line_key ORDER BY first_id'''))
    dispositions = {}
    candidates = []
    for group in key_groups:
        physical = list(db.execute('SELECT export_id,body FROM exports WHERE line_key=? ORDER BY export_id', (group['line_key'],)))
        if not group['line_key'] or group['payloads'] != 1:
            reason = 'missing_transaction_key' if not group['line_key'] else 'conflicting_transaction_key'
            for row in physical:
                dispositions[row['export_id']] = {'status': 'quarantine', 'reason': reason}
            continue
        for row in physical[1:]:
            dispositions[row['export_id']] = {'status': 'duplicate', 'reason': 'duplicate_exact', 'duplicate_of_export_row_id': physical[0]['export_id']}
        candidates.append(json.loads(physical[0]['body']))
    validated = {}
    for row in candidates:
        row_id = row['export_row_id']
        try:
            if not row['order_id']:
                raise ValueError('missing_order_id')
            if row['record_type'] not in ('SALE', 'RETURN'):
                raise ValueError('invalid_record_type')
            if row['currency'] != 'ZAR':
                raise ValueError('unsupported_currency')
            quantity = units(row['quantity'])
            if row['product_id'] not in lookup and row['product_id'] not in conflicting_products:
                raise ValueError('unknown_product')
            if row['product_id'] in conflicting_products:
                raise ValueError('conflicting_lookup_key')
            product = lookup[row['product_id']]
            when = parsed_date(row['date_text'], row['date_format_hint'])
            if row['record_type'] == 'SALE' and row['original_transaction_line_id']:
                raise ValueError('sale_has_original_reference')
            try:
                price = cents(row['unit_price']) if row['unit_price'] else cents(product['unit_price'])
            except ValueError as error:
                raise ValueError('invalid_price') from error
            try:
                amount = cents(row['line_amount']) if row['line_amount'] else price * quantity
            except ValueError as error:
                raise ValueError('invalid_amount') from error
            if amount != price * quantity:
                raise ValueError('amount_mismatch')
            validated[row['transaction_line_id']] = {
                **row, 'event_date': when, 'quantity_int': quantity,
                'unit_price_cents': price, 'amount_cents': amount,
                'category': product['category'], 'product_name': product['product_name']}
        except ValueError as error:
            dispositions[row_id] = {'status': 'quarantine', 'reason': str(error)}
    # Validate returns individually, then reject every otherwise eligible return
    # in an oversubscribed original-sale group. No source-order allocation.
    sold = {key: row for key, row in validated.items() if row['record_type'] == 'SALE'}
    db.execute('CREATE TABLE return_candidates (original_key TEXT, export_id TEXT, quantity INTEGER, sold_quantity INTEGER)')
    eligible_returns = set()
    for row in validated.values():
        if row['record_type'] != 'RETURN':
            continue
        row_id = row['export_row_id']
        original = sold.get(row['original_transaction_line_id'])
        if not row['original_transaction_line_id']:
            dispositions[row_id] = {'status': 'quarantine', 'reason': 'return_missing_original'}
        elif not original:
            dispositions[row_id] = {'status': 'quarantine', 'reason': 'return_original_not_valid_sale'}
        elif original['product_id'] != row['product_id'] or original['currency'] != row['currency']:
            dispositions[row_id] = {'status': 'quarantine', 'reason': 'return_product_currency_mismatch'}
        elif row['event_date'] < original['event_date']:
            dispositions[row_id] = {'status': 'quarantine', 'reason': 'return_before_sale'}
        elif row['unit_price_cents'] != original['unit_price_cents']:
            dispositions[row_id] = {'status': 'quarantine', 'reason': 'return_price_mismatch'}
        else:
            eligible_returns.add(row_id)
            db.execute('INSERT INTO return_candidates VALUES (?,?,?,?)',
                       (row['original_transaction_line_id'], row_id, row['quantity_int'], original['quantity_int']))
    oversubscribed = {row[0] for row in db.execute("""SELECT original_key FROM return_candidates
        GROUP BY original_key HAVING SUM(quantity)>MAX(sold_quantity)""")}
    rows = []
    for row in sorted(validated.values(), key=lambda item: item['export_row_id']):
        row_id = row['export_row_id']
        if row['record_type'] == 'RETURN':
            if row_id not in eligible_returns:
                continue
            if row['original_transaction_line_id'] in oversubscribed:
                dispositions[row_id] = {'status': 'quarantine', 'reason': 'cumulative_returns_exceed_sale'}
                continue
        if not start <= row['event_date'] <= end:
            dispositions[row_id] = {'status': 'excluded', 'reason': 'out_of_window'}
            continue
        dispositions[row_id] = {'status': 'included', 'reason': 'included'}
        rows.append(row)
    db.execute('CREATE TABLE included (month TEXT, record_type TEXT, quantity INTEGER, amount INTEGER, product_id TEXT, category TEXT, line_key TEXT, order_id TEXT)')
    db.executemany('INSERT INTO included VALUES (?,?,?,?,?,?,?,?)',
                   [(r['event_date'].isoformat()[:7], r['record_type'], r['quantity_int'], r['amount_cents'],
                     r['product_id'], r['category'], r['transaction_line_id'], r['order_id']) for r in rows])
    monthly = {}
    for group in db.execute('''SELECT month, COUNT(*) AS accepted_rows,
        SUM(CASE WHEN record_type='SALE' THEN 1 ELSE 0 END) AS sale_rows,
        SUM(CASE WHEN record_type='RETURN' THEN 1 ELSE 0 END) AS return_rows,
        SUM(CASE WHEN record_type='SALE' THEN quantity ELSE 0 END) AS sold_units,
        SUM(CASE WHEN record_type='RETURN' THEN quantity ELSE 0 END) AS returned_units,
        COUNT(DISTINCT CASE WHEN record_type='SALE' THEN order_id ELSE NULL END) AS distinct_sale_orders,
        SUM(CASE WHEN record_type='SALE' THEN amount ELSE 0 END) AS gross_sales_cents,
        SUM(CASE WHEN record_type='RETURN' THEN amount ELSE 0 END) AS refunds_cents,
        SUM(CASE WHEN record_type='SALE' THEN amount ELSE -amount END) AS net_revenue_cents
        FROM included GROUP BY month ORDER BY month'''):
        monthly[group['month']] = {key: group[key] for key in group.keys() if key != 'month'}
        monthly[group['month']]['net_units'] = group['sold_units'] - group['returned_units']
    statuses = Counter(value['status'] for value in dispositions.values())
    reasons = Counter(value['reason'] for value in dispositions.values() if value['status'] == 'quarantine')
    assert sum(statuses.values()) == len(sales), 'Every physical raw row must reconcile once'
    result = {
        'period': {'start': start.isoformat(), 'end': end.isoformat()},
        'raw_rows': len(sales), 'unique_business_keys': len(key_groups),
        'nonblank_business_keys': len({r['transaction_line_id'] for r in clean_sales if r['transaction_line_id']}),
        'included_rows': statuses['included'], 'duplicate_rows_removed': statuses['duplicate'],
        'quarantined_rows': statuses['quarantine'], 'out_of_period_rows': statuses['excluded'],
        'raw_lookup_rows': len(prices), 'usable_lookup_keys': len(lookup),
        'duplicate_lookup_rows_removed': duplicate_lookup_rows,
        'conflicting_product_keys': sorted(conflicting_products),
        'quarantine_reasons': dict(sorted(reasons.items())), 'monthly': monthly,
        'gross_sales_cents': sum(x['gross_sales_cents'] for x in monthly.values()),
        'refunds_cents': sum(x['refunds_cents'] for x in monthly.values()),
        'net_revenue_cents': sum(x['net_revenue_cents'] for x in monthly.values()),
        'dispositions': dict(sorted(dispositions.items())),
        'resolved_lookup': [{**lookup[key], 'unit_price_cents': cents(lookup[key]['unit_price'])} for key in sorted(lookup)],
        'accepted_lines': [{
            'export_row_id': row['export_row_id'], 'transaction_line_id': row['transaction_line_id'],
            'order_id': row['order_id'], 'original_transaction_line_id': row['original_transaction_line_id'],
            'category': row['category'], 'product_name': row['product_name'], 'currency': row['currency'],
            'price_origin': 'transaction' if row['unit_price'] else 'product_lookup',
            'amount_origin': 'recorded' if row['line_amount'] else 'calculated',
            'event_date': row['event_date'].isoformat(), 'record_type': row['record_type'],
            'product_id': row['product_id'], 'quantity': row['quantity_int'],
            'unit_price_cents': row['unit_price_cents'], 'amount_cents': row['amount_cents'],
            'signed_revenue_cents': row['amount_cents'] if row['record_type'] == 'SALE' else -row['amount_cents']}
            for row in rows]
    }
    march = monthly.get('2026-03', {}).get('net_revenue_cents', 0)
    april = monthly.get('2026-04', {}).get('net_revenue_cents', 0)
    result['comparison'] = {'net_change_cents': april - march,
        'net_change_percent': str((Decimal(april - march) * 100 / Decimal(march)).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)) if march else None}
    db.close()
    return result


def derive_variants(root: Path = PACK, variants=VARIANTS, start=None, end=None) -> dict:
    policy = json.loads((root / 'POLICY.json').read_text(encoding='utf-8'))
    if policy['pack_id'] != 'shop-revenue-v1' or policy['policy_version'] != '1.0.0':
        raise ValueError('Independently review changed policy before accepting new answers')
    if tuple(policy['raw_sales_columns']) != SALES_COLUMNS or tuple(policy['raw_product_columns']) != PRICE_COLUMNS:
        raise ValueError('Published columns differ from the independently reviewed schema')
    first = date.fromisoformat(start or policy['reporting_start'])
    last = date.fromisoformat(end or policy['reporting_end'])
    result = {}
    for variant in variants:
        folder = root / 'raw' / variant
        result[variant] = reconcile(read_csv(folder / 'sales_export.csv', SALES_COLUMNS),
                                    read_csv(folder / 'product_prices.csv', PRICE_COLUMNS), first, last)
    return result


def compare_answers(calculations: dict, root: Path = PACK) -> dict:
    """Open declared answers only AFTER the caller completes raw derivation."""
    metrics_map = {
        'raw_rows': 'raw_rows', 'duplicate_export_rows': 'duplicate_rows_removed',
        'included_lines': 'included_rows', 'quarantined_rows': 'quarantined_rows',
        'excluded_out_of_window_lines': 'out_of_period_rows',
        'distinct_nonblank_transaction_keys': 'nonblank_business_keys',
        'net_revenue_cents': 'net_revenue_cents', 'gross_sales_cents': 'gross_sales_cents',
        'refund_cents': 'refunds_cents', 'lookup_raw_rows': 'raw_lookup_rows',
        'lookup_resolved_products': 'usable_lookup_keys',
        'lookup_conflicting_product_ids': 'conflicting_product_keys'}
    month_map = {'sale_lines': 'sale_rows', 'return_lines': 'return_rows',
        'sale_orders': 'distinct_sale_orders', 'units_sold': 'sold_units',
        'units_returned': 'returned_units', 'net_units': 'net_units',
        'gross_sales_cents': 'gross_sales_cents', 'refund_cents': 'refunds_cents',
        'net_revenue_cents': 'net_revenue_cents'}
    errors = []
    summary = {}
    def match(actual, declared, label):
        if actual != declared:
            errors.append(f'{label}: independent={actual!r}, declared={declared!r}')
    for variant, result in calculations.items():
        folder = root / 'solutions' / variant
        expected = json.loads((folder / 'expected_metrics.json').read_text(encoding='utf-8'))
        match(expected['variant'], variant, variant + ' variant label')
        match(expected['policy_version'], '1.0.0', variant + ' policy')
        for declared, independent in metrics_map.items():
            match(result[independent], expected[declared], variant + ' ' + declared)
        match(set(result['monthly']), set(expected['months']), variant + ' month set')
        for month, values in result['monthly'].items():
            for declared, independent in month_map.items():
                match(values[independent], expected['months'][month][declared], f'{variant} {month} {declared}')
        match(sum(m['sale_rows'] for m in result['monthly'].values()), expected['included_sale_lines'], variant + ' sale lines')
        match(sum(m['return_rows'] for m in result['monthly'].values()), expected['included_return_lines'], variant + ' return lines')
        match(sum(m['net_units'] for m in result['monthly'].values()), expected['net_units'], variant + ' net units')
        orders = {line['order_id'] for line in result['accepted_lines'] if line['record_type'] == 'SALE'}
        match(len(orders), expected['distinct_in_period_sale_orders'], variant + ' distinct sale orders')
        match(result['comparison']['net_change_cents'], expected['monthly_change_cents'], variant + ' change cents')
        match(result['comparison']['net_change_percent'], expected['monthly_change_percent'], variant + ' change percent')
        reason_counts = dict(Counter(item['reason'] for item in result['dispositions'].values()))
        match(reason_counts, expected['reason_counts'], variant + ' reason counts')
        reviewed = set(metrics_map) | {'answer_basis', 'variant', 'policy_version', 'months',
            'included_sale_lines', 'included_return_lines', 'net_units', 'distinct_in_period_sale_orders',
            'monthly_change_cents', 'monthly_change_percent', 'reason_counts'}
        match(set(expected), reviewed, variant + ' reviewed metric fields')
        with (folder / 'decision_log.csv').open(encoding='utf-8', newline='') as stream:
            logged = list(csv.DictReader(stream))
        log_ids = [item['export_row_id'] for item in logged]
        match(len(set(log_ids)), len(log_ids), variant + ' decision log unique physical IDs')
        match(set(log_ids), set(result['dispositions']), variant + ' decision log physical row set')
        for item in logged:
            independent = result['dispositions'].get(item['export_row_id'])
            if independent is None:
                continue
            action = {'included': 'include', 'excluded': 'exclude'}.get(independent['status'], independent['status'])
            match((action, independent['reason']), (item['action'], item['reason']), variant + ' ' + item['export_row_id'])
            if action == 'duplicate':
                match(independent['duplicate_of_export_row_id'], item['duplicate_of_export_row_id'], variant + ' duplicate original')
        with (folder / 'cleaned_sales.csv').open(encoding='utf-8', newline='') as stream:
            cleaned = list(csv.DictReader(stream))
        by_id = {item['transaction_line_id']: item for item in cleaned}
        match(len(by_id), len(cleaned), variant + ' cleaned unique business keys')
        match(set(by_id), {item['transaction_line_id'] for item in result['accepted_lines']}, variant + ' accepted line set')
        for item in result['accepted_lines']:
            independent = {key: str(item[key]) for key in ('transaction_line_id', 'export_row_id', 'order_id',
                'record_type', 'original_transaction_line_id', 'product_id', 'product_name', 'category',
                'quantity', 'unit_price_cents', 'price_origin', 'amount_origin', 'currency')}
            independent.update(date=item['event_date'], month=item['event_date'][:7], signed_amount_cents=str(item['signed_revenue_cents']))
            match(independent, by_id.get(item['transaction_line_id']), variant + ' cleaned ' + item['transaction_line_id'])
        with (folder / 'resolved_product_lookup.csv').open(encoding='utf-8', newline='') as stream:
            declared_lookup = list(csv.DictReader(stream))
        independent_lookup = [{key: str(item[key]) for key in ('product_id', 'product_name', 'category',
            'unit_price_cents', 'currency', 'price_record_id')} for item in result['resolved_lookup']]
        match(independent_lookup, sorted(declared_lookup, key=lambda item: item['product_id']), variant + ' resolved lookup')
        summary[variant] = {'raw_rows_checked': len(logged), 'accepted_lines_checked': len(cleaned),
            'net_revenue_cents': result['net_revenue_cents'], 'monthly_change_percent': result['comparison']['net_change_percent']}
    if errors:
        raise ValueError('Independent reconciliation failed:\n' + '\n'.join(errors[:40]))
    return {'status': 'PASS', 'method': 'Independent raw CSV staging/SQL partitions and exact Decimal cents; no builder imports',
            'variants': summary, 'physical_rows_checked': sum(x['raw_rows_checked'] for x in summary.values()),
            'accepted_lines_checked': sum(x['accepted_lines_checked'] for x in summary.values()),
            'claim_limit': 'Dataset/accounting consistency only; no learner or tool competence is certified.'}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pack', '--root', dest='root', type=Path, default=PACK, help='Extracted shop-revenue-v1 directory')
    parser.add_argument('--variant', choices=VARIANTS)
    parser.add_argument('--start', help='Inclusive ISO policy start date (derive-only override)')
    parser.add_argument('--end', help='Inclusive ISO policy end date (derive-only override)')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--compare', action='store_true', help='Compare full answer artifacts after deriving raw results')
    args = parser.parse_args()
    if args.compare and (args.start or args.end):
        parser.error('Comparisons use the published policy dates; omit overrides')
    variants = (args.variant,) if args.variant else VARIANTS
    # Deliberately derive EVERY requested variant before any answer file opens.
    calculations = derive_variants(args.root, variants, args.start, args.end)
    if args.output:
        args.output.write_text(json.dumps(calculations, indent=2), encoding='utf-8')
    if args.compare:
        print(json.dumps(compare_answers(calculations, args.root), indent=2))
    elif not args.output:
        print(json.dumps(calculations, indent=2))
    else:
        print('Independent raw reconciliation written to', args.output)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
