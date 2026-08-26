# Key insights

Computed from `fact_formulary_access` (6 molecules, 11 provinces, 3,073 rows), the `sql/views/fact_formulary_access.sql`
BigQuery view (see `docs/data_dictionary.md`). The dashboard computes these live from the same data when
you change the molecule filter — this file is the snapshot as of the data pulled for this project, with the
reasoning spelled out.

## 1. Saskatchewan and Alberta list generics fastest; Quebec and Manitoba lag by 3–6×

Pooling all six tracked molecules, average days from national generic market entry to provincial formulary
coverage:

| Province | Avg. days | |
|---|---:|---|
| Saskatchewan | 147.5 | fastest |
| Alberta | 151.5 | |
| Ontario | 169.6 | |
| Nova Scotia | 192.8 | |
| Newfoundland and Labrador | 193.4 | |
| New Brunswick | 212.8 | |
| British Columbia | 227.3 | |
| Prince Edward Island | 265.7 | |
| Manitoba | 478.0 | |
| Quebec | 821.3 | |
| Yukon | 849.2 | smallest sample, see caveat below |

Saskatchewan and Alberta are the only two provinces whose generic-pricing tiers are stated as explicit
numbers in the CIHI Reimbursement Policies text (75%/85% → 50% → 25%/35%) rather than a general reference
to "the pan-Canadian framework" — whether that transparency is a cause or just a correlate of faster
listing isn't something this dataset can prove, but the two facts sit together.

**Caveat on Yukon**: its *pooled* average looks like the slowest province, but per-molecule it swings from
fastest (Apixaban: 21.5 days, the fastest of any province for that molecule) to slowest (Atorvastatin:
1,515.9 days). With the smallest population of the 11 provinces and no generic-pricing policy of its own
(it follows Alberta/BC supplier prices per its own stated practice), its formulary-listing timing looks
driven by a handful of large, molecule-specific administrative gaps rather than a stable "slow province"
pattern. Manitoba and Quebec's slow rankings are more consistent molecule-to-molecule and are the more
defensible "structurally slower" claim.

## 2. Sandoz enters early, and it isn't a one-off

Sandoz-branded generics appear across **all 6** of the tracked molecules. Averaged across every
province-listing where a Sandoz product appears, its entrant rank is **#1.64** versus a **#5.05** field
average (208 Sandoz province-listings total). It was the very **first** generic entrant recorded in **123
of 208** (59%) of those listings. Two of the six molecules — lenalidomide and dimethyl fumarate — have a
Sandoz Canada press release explicitly claiming an early/first launch, and in both cases the press
release's stated launch date matches the earliest generic `din_market_date` observed in the CIHI data
exactly (2021-09-01 and 2021-10-04 respectively) — see `data/reference/molecule_loe_context.csv` for the
citations.

## 3. Modeled: fast provinces reach the price floor faster, on top of listing faster

Because `modeled_price_pct_of_brand` is keyed to *that province's own* count of listed generics (not a
national clock), a province that's slow to add a 2nd or 3rd generic — e.g. Quebec or Manitoba — stays at a
higher modeled price tier for longer, compounding on top of its slower initial listing. A province that
lists three generics within its first year (common in Saskatchewan/Alberta for the higher-volume molecules
in this set) reaches the 25%/35% floor within that same year; a province that takes 2–4 years to reach a
third generic listing (seen in Quebec for rosuvastatin and atorvastatin) stays above that floor for the
same stretch. This is a policy-rule projection, not an observed transaction price — see `docs/sources.md`.

## 4. The "since 2020" cohort tells a faster, cleaner story than the mature statins

Apixaban, sitagliptin, lenalidomide, and dimethyl fumarate (all first-generic 2021–2022) show materially
lower average days-to-coverage than the two mature statins (atorvastatin, rosuvastatin — first-generic
2010/2012), independent of province. Part of this is simply that the pan-Canadian Tiered Pricing Framework
and generic-substitution infrastructure matured considerably between 2010 and 2021; it's a reasonable
read that provincial formulary processes have gotten faster over the last decade, not just for these six
molecules specifically.
