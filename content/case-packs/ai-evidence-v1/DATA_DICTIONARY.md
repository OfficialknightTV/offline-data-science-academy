# Dictionary and claim authority

Each variant has brief.json (task/date/authority/planning constraints), product_facts.csv (approved title records), approved_prices.csv (approved price/currency/date records), a superseded flyer, a newer unapproved promotion and an authored flawed simulation. Those last three support diagnosis; no stock, customer, income, current promotion or action approval follows from them.

Product fields: fact_id is a source reference; sku is an exact requested identifier; approved_title is its authorised name. Conflicting different nonblank names yield title_conflict; none yields missing_title. Preserve separate price evidence even when a title is unresolved.

Price fields: price_id is a source reference; currency is ZAR or USD; unit_price_cents is positive canonical integer text; valid_from is inclusive and valid_to exclusive. Both endpoints are exact valid YYYY-MM-DD dates with start before end. An invalid approved scope blocks pricing that SKU until correction. Different active price/currency values conflict. Agreeing active sources can support a field; retain references. Missing/expired or unsupported prices remain null, never zero or an inferred promotion.

Reference catalogue grain: one row per requested SKU. title_status and price_status are independent. source_refs retains source IDs for inspection; the list itself is not substantive review. No stock/delivery/promotion/customer assertion is implied by a supported price.

Economics is hypothetical ZAR planning. Service fee minus specified refunds is modeled net revenue; subtract specified direct cash costs for cash remainder, then hours times hour-value for labor-adjusted remainder. Product gross=price*modeled sales; refunds=price*refund units. The fictional fee is on gross, rounded to cents with half cents up; processing applies to every sale including refunded ones. Fixed cost and creation/support hours remain at zero sales. Tax/other overhead can be omitted. These are declared assumptions, never actual provider terms, earnings or demand.

Review distinguishes supplied facts, assumptions, simulations, planned tests, actual optional execution, bounded checks and a person's judgement. All core tasks can be completed from written evidence offline.

The economics describes the learner service and generic kit, not sales of the shop catalogue items. Its declared planning currency is ZAR; a catalogue USD price is not converted into these scenarios.
