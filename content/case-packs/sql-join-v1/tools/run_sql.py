"""Offline CSV-to-SQL workspace. Standard library only; keeps raw fields as text."""
import argparse
import csv
from datetime import date
import re
import sqlite3
from pathlib import Path

VARIANTS = ('worked', 'guided', 'independent', 'difficult')
ORDER_FIELDS = ['order_line_id','order_id','ordered_on','product_id','currency','quantity']
PRICE_FIELDS = ['history_row_id','product_id','currency','valid_from','valid_to','unit_price_cents']


def iso_day(value):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def positive_int(value, maximum):
    return bool(re.fullmatch(r'[1-9][0-9]*', value)) and int(value) <= maximum


def read_csv(path, fields):
    with path.open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != fields:
            raise ValueError('Unexpected CSV header: ' + str(path))
        rows = list(reader)
    if any(None in row or any(v is None for v in row.values()) for row in rows):
        raise ValueError('CSV field count differs from its header.')
    if len(rows) > 5000:
        raise ValueError('This small teaching workspace accepts at most 5000 rows per file.')
    return rows


def connect(pack, variant):
    if variant not in VARIANTS:
        raise ValueError('Unknown case variant.')
    orders = read_csv(pack/'raw'/variant/'orders.csv', ORDER_FIELDS)
    prices = read_csv(pack/'raw'/variant/'price_history.csv', PRICE_FIELDS)
    for name, records, key in [('orders', orders, 'order_line_id'), ('price history', prices, 'history_row_id')]:
        identifiers = [row[key] for row in records]
        if any(not value for value in identifiers) or len(identifiers) != len(set(identifiers)):
            raise ValueError(name + ' source row identifiers must be present and unique.')
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    db.execute('CREATE TABLE orders(order_line_id TEXT PRIMARY KEY, order_id TEXT, ordered_on TEXT, product_id TEXT, currency TEXT, quantity TEXT, input_valid INTEGER, quantity_int INTEGER)')
    db.execute('CREATE TABLE price_history(history_row_id TEXT PRIMARY KEY, product_id TEXT, currency TEXT, valid_from TEXT, valid_to TEXT, unit_price_cents TEXT, interval_valid INTEGER, price_valid INTEGER, price_int INTEGER)')
    for row in orders:
        qty_ok = positive_int(row['quantity'], 1000)
        valid = bool(row['order_id']) and iso_day(row['ordered_on']) and qty_ok and bool(re.fullmatch(r'[A-Z][A-Z0-9-]*', row['product_id'])) and row['currency'] in {'ZAR', 'USD'}
        db.execute('INSERT INTO orders VALUES(?,?,?,?,?,?,?,?)', [row[f] for f in ORDER_FIELDS] + [int(valid), int(row['quantity']) if qty_ok else None])
    for row in prices:
        if not re.fullmatch(r'[A-Z][A-Z0-9-]*', row['product_id']) or row['currency'] not in {'ZAR', 'USD'}:
            raise ValueError('A price key is unassignable; resolve the source before analysis.')
        period_ok = iso_day(row['valid_from']) and (row['valid_to'] == '' or (iso_day(row['valid_to']) and row['valid_from'] < row['valid_to']))
        price_ok = positive_int(row['unit_price_cents'], 1000000)
        db.execute('INSERT INTO price_history VALUES(?,?,?,?,?,?,?,?,?)', [row[f] for f in PRICE_FIELDS] + [int(period_ok), int(price_ok), int(row['unit_price_cents']) if price_ok else None])
    db.commit()
    return db


def query(pack, variant, sql):
    db = connect(pack, variant)
    try:
        cursor = db.execute(sql)
        if cursor.description is None:
            raise ValueError('Use one SELECT statement (WITH is allowed).')
        return [column[0] for column in cursor.description], [dict(row) for row in cursor]
    finally:
        db.close()


def write_csv(path, fields, rows):
    # Never replace a frozen input, even if the caller chooses an awkward path.
    if 'raw' in path.resolve().parts:
        raise ValueError('Choose an output outside a raw directory.')
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pack', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--variant', choices=VARIANTS, default='worked')
    parser.add_argument('--query', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    fields, rows = query(args.pack, args.variant, args.query.read_text(encoding='utf-8'))
    write_csv(args.output, fields, rows)
    print(f'SQLite {sqlite3.sqlite_version}: wrote {len(rows)} rows to {args.output}. Raw inputs retained.')
