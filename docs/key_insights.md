# Key insights

Two scopes now exist in `data/processed/fact_formulary_access.csv`: 6 **featured** molecules (sourced
launch narrative, cited in `data/reference/molecule_loe_context.csv`) and 440 molecules total (automatic
shortlist, `data/reference/molecule_shortlist_broad.csv` — see `docs/sources.md`). The numbers below are
pooled across the **6 featured molecules only**, to keep this file matching exactly what the dashboard
shows when no broad-only molecule is selected. The dashboard computes these live — this file is a snapshot
with the reasoning spelled out.

**Correction note**: generalizing the molecule-grouping rule to build the 440-molecule shortlist surfaced
a real gap in the original manual curation — "Atorvastatin (atorvastatin calcium propylene glycol
solvate)," a real generic salt-form variant, was missing from the original 6-molecule mapping. It's
included now, which shifted Atorvastatin's numbers and, in turn, the pooled figures below (e.g. Ontario
moved from 3rd-fastest to 5th-fastest). Sitagliptin, Rosuvastatin, Lenalidomide, Dimethyl fumarate, and
Apixaban were unaffected — each already matched a single unambiguous label. Numbers in this file reflect
the corrected data.

## 1. Saskatchewan and Alberta list generics fastest; Quebec and Yukon lag by 6×+

Pooling the 6 featured molecules, average days from national generic market entry to provincial formulary
coverage:

| Province | Avg. days | |
|---|---:|---|
| Saskatchewan | 144.5 | fastest |
| Alberta | 146.5 | |
| Nova Scotia | 189.1 | |
| Newfoundland and Labrador | 192.5 | |
| Ontario | 203.1 | |
| New Brunswick | 233.9 | |
| British Columbia | 259.2 | |
| Prince Edward Island | 280.6 | |
| Manitoba | 483.2 | |
| Quebec | 920.0 | |
| Yukon | 924.4 | smallest sample, see caveat below |

Saskatchewan and Alberta are the only two provinces whose generic-pricing tiers are stated as explicit
numbers in the CIHI Reimbursement Policies text (75%/85% → 50% → 25%/35%) rather than a general reference
to "the pan-Canadian framework" — whether that transparency is a cause or just a correlate of faster
listing isn't something this dataset can prove, but the two facts sit together.

**Caveat on Yukon**: its *pooled* average looks like the slowest province, but per-molecule it swings from
fastest (Apixaban: 21.5 days, the fastest of any province for that molecule) to slowest (Atorvastatin:
1,595.3 days). With the smallest population of the 11 provinces and no generic-pricing policy of its own
(it follows Alberta/BC supplier prices per its own stated practice), its formulary-listing timing looks
driven by a handful of large, molecule-specific administrative gaps rather than a stable "slow province"
pattern. Manitoba and Quebec's slow rankings are more consistent molecule-to-molecule and are the more
defensible "structurally slower" claim — Quebec alone is slowest-or-near-slowest for both statins
(Rosuvastatin: 1,564.1 days in Quebec specifically).

## 2. Sandoz enters early, and it isn't a one-off

Sandoz-branded generics appear across **all 6** featured molecules. Averaged across every province-listing
where a Sandoz product appears, its entrant rank is **#1.66** versus a **#5.2** field average (208 Sandoz
province-listings total). It was the very **first** generic entrant recorded in **123 of 208** (59%) of
those listings. Two of the six molecules — lenalidomide and dimethyl fumarate — have a Sandoz Canada press
release explicitly claiming an early/first launch, and in both cases the press release's stated launch date
matches the earliest generic `din_market_date` observed in the CIHI data exactly (2021-09-01 and
2021-10-04 respectively) — see `data/reference/molecule_loe_context.csv` for the citations.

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

## 5. The pattern holds outside the featured 6 (exploratory, not verified per-molecule)

The broader 440-molecule shortlist (no sourced narrative, but the same real formulary dates) shows a
similar shape on spot-checking, not just for the featured 6. Olanzapine (185 generic DINs, the most of any
tracked molecule) and quetiapine (178) both put Quebec and Yukon as the two slowest provinces by a wide
margin (Olanzapine: Quebec 2,070 days, Yukon 1,984; Quetiapine: Yukon 1,836, Quebec 1,574), and Alberta
among the fastest in both (129 and 217 days). Saskatchewan's fast ranking doesn't fully replicate for
quetiapine (it's mid-pack there, at 338 days, behind Ontario) — so "Alberta fast / Quebec-Yukon slow" is
the part of the pattern that holds up on spot-checking; "Saskatchewan is always fastest" doesn't. This
wasn't fact-checked molecule-by-molecule the way the featured 6 were — treat it as a spot-check, not a
sourced claim.
