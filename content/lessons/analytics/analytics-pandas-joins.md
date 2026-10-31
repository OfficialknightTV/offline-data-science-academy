# pandas: merge tables without inflating the evidence
## Relational reasoning applies outside SQL too
A merge links rows through keys. Before merging, state each table's grain and the intended relationship: one-to-one, one-to-many or many-to-one. Most enrichment tasks attach one lookup record to many transactions. If the lookup key is duplicated, the result can multiply transaction rows and inflate totals.

## Worked external merge
```python
import pandas as pd

sales = pd.read_csv("starter_sales.csv")
owners = pd.DataFrame({
    "product": ["Notebook", "Pen Set", "Water Bottle", "Desk Lamp"],
    "owner": ["Asha", "Joel", "Asha", "Nandi"]
})
enriched = sales.merge(owners, on="product", how="left",
                       validate="many_to_one", indicator=True)
print(len(enriched))
print(enriched["revenue"].sum())
print((enriched["_merge"] == "left_only").sum())
```
Expected outputs are 6, 997.0 and 0 for the supplied file. validate="many_to_one" asks pandas to reject a lookup with multiple matches per product. indicator=True creates a record of which rows matched. A left merge retains unmatched transactions; an inner merge can silently lose them.

## An intentional failure to learn from
Outside the Academy, add a second Notebook row with another owner to the owners table. The validated merge should fail. Do not remove the validation just to obtain a dataframe. Inspect why two owners exist and decide whether the business rule is wrong, the key is incomplete, or the source contains an error. A product may need a region or effective date as part of its true key.

## Workflow for a trustworthy merge
1. Record input row counts, key uniqueness and revenue totals.
2. Normalise key formats only with an explained rule.
3. Choose a join type and cardinality explicitly.
4. Inspect unmatched records and conflicting keys.
5. Reconcile output count and totals with the intended relationship.
6. Save the merge policy and remaining limitations beside the result.

## Common mistakes
Missing keys can behave differently across tools; inspect them explicitly instead of assuming SQL and pandas match every null case. Rounding or uppercasing a key may create unintended matches. A matching owner name does not verify ownership rights or whether a record is current. A successful technical merge says nothing about the business meaning unless the relationship is appropriate.

## Your turn
Write a merge contract for a sales table and a price list whose prices change over time. Explain why product alone may be insufficient, which additional keys you need, and how you will detect uncovered dates. Check yourself: the answer should identify a grain, expected cardinality, unmatched policy and reconciliation measures.

## Sources
pandas merge documentation: https://pandas.pydata.org/docs/user_guide/merging.html
