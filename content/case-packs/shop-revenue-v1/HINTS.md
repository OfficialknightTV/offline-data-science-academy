# Staged hints — stop when you can continue

## Source and grain

**Hint 1:** Find the physical source-row ID and the claimed business event ID. They answer different questions.

**Hint 2:** Compare every business field inside repeated event keys. Equal payloads after declared normalization permit one retained event; conflicting quantity/amount is not an ordinary extra copy.

**Hint 3:** Log one disposition per raw row before calculating revenue. The four action counts must reconcile to original row count.

## Lookup and missing values

**Hint 1:** Count rows per normalized product key before joining. Two rows may be equal copies or contradictory evidence.

**Hint 2:** Build one coherent reviewed lookup row per product and retain an exception list. Exact VLOOKUP still arbitrarily picks the first row from an unreviewed nonunique table. Expose unresolved keys; do not use IFERROR(...,0) to hide them.

**Hint 3:** Trace price provenance: valid explicit transaction price first, otherwise reviewed lookup. Multiply positive integer quantity by integer cents. A blank amount and a contradictory amount require different handling.

## Dates and returns

**Hint 1:** Display formatting cannot prove whether 04/03 means March 4 or April 3. Use supplied metadata or an unambiguous written date.

**Hint 2:** Raw return values are positive absolute credits. Apply one minus sign after inspecting the original sale's product, date and price.

**Hint 3:** Sum otherwise-eligible returned units by original before choosing the group's state. Accepting the first return solely because of row order invents which refund was real.

## Reconciliation and repairs

**Hint 1:** More rows after joining may mean a broken join. Compare counts and distinct event keys before/after it.

**Hint 2:** Group accepted events by event month, report quarantined evidence separately and compare against March net, rather than raw-row count. Missing amounts are not zero.

**Hint 3:** Label partial outputs after a failed workflow, preserve input and rerun from frozen raw files in a fresh working folder. Use source hashes, row counts and declared rules to diagnose the failure.

Request the separate answer files only after your own calculation and brief. A matched total is one check; substantive review still inspects formulas/code, decisions and explanation.
