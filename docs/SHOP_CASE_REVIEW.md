# Independent programmatic review: Shop Revenue v1

Reviewed 31 October 2026 by a separate Codex checker agent. **This is an agent/programmatic review, not a human review, learner trial, spreadsheet execution review or certification of competence.**

## Technical decision

**PASS for frozen raw data, reference classifications and accounting answers under policy 1.0.0.** There were zero divergences between the independently computed results and the candidate reference artifacts. The wider teaching, spreadsheet and app-release gates are recorded by the release owner; this record does not mark those gates complete.

The checker independently reconciled all **733 physical export rows** and all **495 accepted monetary lines** across four changed datasets. It compared every row's action/reason, retained duplicate reference, accepted line ID/date/order/product/category/quantity/unit price/signed amount/source fields, resolved lookup records, monthly and overall counts, units, gross sales, refunds, net activity, distinct sale orders and percentage changes. It checked the row equation `raw = include + duplicate + quarantine + exclude` and exact-cent equality rather than floating-point approximations.

| Variant | Raw rows | Include | Duplicate | Quarantine | Exclude | March net ZAR | April net ZAR | Change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Worked | 25 | 18 | 3 | 4 | 0 | 442.09 | 306.25 | -30.73% |
| Guided | 218 | 140 | 64 | 12 | 2 | 4,665.28 | 4,042.61 | -13.35% |
| Independent | 214 | 158 | 38 | 16 | 2 | 4,980.73 | 4,525.02 | -9.15% |
| Difficult | 276 | 179 | 76 | 19 | 2 | 4,913.79 | 4,014.84 | -18.29% |

These are fictional classroom event totals, not audited accounting revenue or observed customer/business outcomes. Quarantined money is unresolved, not zero. No profit or causal promotion-effect claim follows from these figures.

## Independence and provenance of the check

The checker read the frozen raw CSV files and the declared `POLICY.json`; it did not import the data builder, application grader or reference evaluator. It used a separately written in-memory SQLite implementation for business-key partitions, lookup groups, return-group checks and aggregations, with Python `Decimal` for exact source-money parsing.

All four independent raw derivations were completed and sealed **before candidate answer metrics were computed/written or opened by the checking agent**. The first seal was recorded at `2026-10-31T14:02:29.325465+00:00`:

- Initial independent checker SHA-256: `9011547bd0e9865c3d8e4fa7737be8db65333df5fc64e6c31c0267623537aec8`.
- First raw-result SHA-256: `449ff614249872e5ec1975b67c48dac73f8cae5149dfbb2065071db1310a1730`.
- All eight raw-file hashes still matched that seal when reference artifacts were opened and compared.

The final checker subsequently added artifact comparisons, complete output metadata and the portable CLI without changing the raw classifications or monetary results. Detailed derivation/seal files are retained in the ignored local `.academy-sync/shop-independent-*` files; they contain synthetic case data, not real learner records. The executable check and its tests are versioned in the repository.

The data's authored catalogue and deterministic generation use local Python standard-library inputs. The supplied data are declared fictional and dedicated under the pack's CC0 notice; that notice explicitly excludes protected MBANI artwork, software, third-party documentation and instructional text. This review is not a legal opinion about licences.

## Failure scenarios checked

Twenty targeted tests pass, including these separately hand-reconciled counterexamples:

- Adding positive refund amounts inflates net activity; the return sign is applied once and a month can legitimately have negative net activity.
- Physical duplicate exports are identified by normalized transaction-line payload, not repeated products or whole-order IDs. Money strings `12`, `12.0` and `12.00` compare exactly; invalid currency notation is not silently coerced.
- A four-row naive join can represent only one accepted line when both exports and product lookup rows repeat. Exact-match VLOOKUP still needs a uniqueness check; a conflicting lookup key is not resolved by taking its first match.
- Missing price/amount is reconstructed only under the declared evidence rule; unknown products and explicit amount mismatches remain quarantined.
- Date hints distinguish `03/04` meanings. Ambiguous distinct day/month values are not guessed from the PC locale; same day/month and unambiguous values follow the explicit policy.
- Returns before the original sale, wrong refund prices and invalid original references are exceptions. Valid out-of-window originals can support in-window credits without importing the original sale into the KPI.
- Over-return groups quarantine **all otherwise eligible returns**, including the effect of out-of-window returns. Reordering either raw table does not change the answer.
- A missing return price is not invented from the original sale when the declared explicit-else-catalog rule leaves conflicting evidence. A credit note or a revised declared policy is needed.
- Editing an expected headline total, one accepted signed amount or one physical-row disposition causes the independent comparison to fail even when other totals remain unchanged.

The automated checks establish consistency of supplied artifacts under a declared rule. A learner who copies the reference numbers, submits a file, passes a quiz or supplies keywords has not thereby demonstrated spreadsheet, analytical or professional competence. The independent workbook/brief still requires an accurately labelled substantive rubric review.

## Reproduction

From the repository:

```text
python -m unittest tests.test_shop_case_reconciliation -q
python scripts/check_shop_case.py --pack content/case-packs/shop-revenue-v1 --compare
```

The checker has no repository imports or nonstandard dependencies. A copy was executed successfully as `solutions/reproduce.py` in a fresh extracted-style temporary folder containing only the policy, raw tables and reference artifacts: all 733 physical rows and 495 accepted lines passed. Once the same copy is bundled, an extracted pack can reproduce the check offline with local Python installed:

```text
python solutions/reproduce.py --pack . --compare
python solutions/reproduce.py --pack . --variant independent --output independent-reconciliation.json
```

Raw derivation completes before the command opens reference answer files. The latter command derives raw results without comparing/reading reference answers. The `--variant` selector supports `worked`, `guided`, `independent` and `difficult`.

## Boundaries still requiring separate evidence

This review does not establish learner usability, instructor/pedagogy quality, actual spreadsheet-formula execution, workbook accessibility, a live cloud deployment, certificate eligibility or whole-course quality. The release owner must retain the separate tests/review records for those claims. No real learner database, issued certificate, QR code, artwork or cloud state was changed during this check.
