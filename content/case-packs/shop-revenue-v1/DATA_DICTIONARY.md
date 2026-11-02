# Data dictionary and interpretation

CSV files are UTF-8 with a header, comma separator, decimal-point money and no thousands separators. Empty means missing. Import IDs and raw dates as text. Outer-whitespace/case defects are deliberate; normalization does not permit inventing an ID.

## Sales export — one physical export row

| Field | Meaning and handling |
|---|---|
| export_row_id | Unique source row identity; preserve it even when the event is duplicated or unresolved. |
| transaction_line_id | Claimed business event ID. Equal exports may repeat it; contradictory payloads make the entire key unresolved. |
| order_id | Order ID; multiple sale lines can share it. This is not the deduplication key. |
| date_text | Raw event date, deliberately mixing ISO, DMY and MDY forms. |
| date_format_hint | Supplied export metadata: ISO, DMY, MDY or blank. Blank does not authorize a locale guess. |
| record_type | SALE or RETURN after normalization. |
| original_transaction_line_id | RETURN's original SALE reference; SALE leaves it blank. |
| product_id | Lookup key; unknown/conflicting keys require an explicit unresolved decision. |
| quantity | Positive integer text. RETURN units are positive; apply the sign to its resulting amount. |
| unit_price | Optional explicit transaction ZAR unit price, at most two decimals. A promotion price can differ from catalogue. |
| line_amount | Optional recorded absolute ZAR line value. Recover missing values only under the rule; recorded amounts must reconcile. |
| currency | ZAR only in this comparison. Another currency cannot be added as if it were ZAR. |

## Product prices — one supplied lookup record, not automatically one row per product

| Field | Meaning |
|---|---|
| price_record_id | Physical lookup row identity; not the transaction join key. |
| product_id | Product key to inspect for coherent duplicate/unique records before joining. |
| product_name | Fictional item description, not a real manufacturer's product. |
| category | Classroom grouping, not an audited taxonomy. |
| unit_price | Coherent reference price for both reporting months; no effective dates resolve contradictions. |
| currency | Reference price currency. |

Equal business lookup rows may collapse after normalized ID, exact-cent price and trimmed descriptions. Contradictory name/category/price/currency on one key stays unresolved. An exact VLOOKUP on a nonunique raw table still picks a first match; exact matching alone does not establish valid join cardinality.

## Decision and cleaned outputs

Solution decision_log.csv accounts for every source export row: action/reason, normalized date/month, type/original, product, quantity, price/signed amount cents, price/amount origin and duplicate source reference. Blank normalized values mean validation stopped before they were justified. Duplicate rows can display the retained event's values for traceability but add no KPI event.

cleaned_sales.csv contains only included events. RETURN signed_amount_cents is negative; raw line_amount was a positive absolute credit. resolved_product_lookup.csv contains coherent unique product keys. expected_metrics.json separates physical/action counts, sale/return lines, distinct sale orders, units and exact-cent monthly sums.

A missing return price first follows the universal catalogue fallback, then must equal the original sale's effective price. If the fallback differs from a discounted original, quarantine rather than invent an actual credit price. Ordinary generated returns have explicit original prices. This conservative classroom policy is not a universal accounting rule.

All otherwise-eligible returns are considered before date-window exclusion. If their cumulative units exceed sold units, all those returns quarantine together, including any outside the reporting window. Keeping an arbitrary subset would invent which credit was real.
