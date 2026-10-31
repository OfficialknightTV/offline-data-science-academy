# Dictionary and source relationships

All eight raw CSV files are UTF-8 with a header and comma delimiter. Source fields remain text; empty means missing, except empty valid_to explicitly means an open end. Dates, when supported, are exact YYYY-MM-DD calendar dates. Money is integer cents; no binary floating-point money is needed. Supported currencies in this bounded fixture are ZAR and USD; no exchange rates are supplied.

orders.csv: one row per source order line, not necessarily one per order.

| Column | Meaning |
|---|---|
| order_line_id | Unique immutable source-line identifier; must not be counted as a distinct customer |
| order_id | Order group; difficult data has two lines per order |
| ordered_on | Ordering date; no time-of-day precision is implied |
| product_id | Product relationship key, not a price-version key |
| currency | Currency of the line; must match the history |
| quantity | Positive integer text, bounded to 1000 under this fixture policy |

price_history.csv: one exported record about a product/currency/period/price payload. A product has multiple legitimate records.

| Column | Meaning |
|---|---|
| history_row_id | Unique source-record identifier, retained through canonicalisation |
| product_id | Product relationship key |
| currency | Price currency; another currency is not a match |
| valid_from | Inclusive start date |
| valid_to | Exclusive end date; blank means open ended |
| unit_price_cents | Positive integer text, at most 1000000; blank and zero are unsupported in this policy |

The loader exposes raw fields plus orders.input_valid, orders.quantity_int, price_history.interval_valid, price_history.price_valid and price_history.price_int. These are documented import checks, not proof that a business policy is appropriate. Canonicalisation groups the complete business payload, excluding only the source history_row_id. Keep the original IDs; MIN(history_row_id) merely labels identical facts and must not select between competing facts.

Decision-log grain is one record per source order_line_id, including invalid/outside/unresolved rows. catalogue_value_cents is null unless disposition is include. candidate_count describes eligible canonical intervals, not confidence. Unsupported or invalid values are not zero. Included-order count means orders with at least one included line; it does not mean every line in those orders was priced. Separate counts and currency totals prevent those interpretations being confused.
