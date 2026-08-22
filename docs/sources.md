# Sources & methodology

This project exists because a more ambitious version of it doesn't: the original brief called for
quarterly generic price trajectories (% of brand price) by molecule and province. That data was tested
directly against the public CIHI Pharmaceutical Data Tool and **does not exist in any publicly downloadable
form** — see "What was ruled out" below. Everything in this dashboard is built from what actually is
public, with a hard line between what's *observed* and what's *modeled*.

## Observed data (real, verifiable, not estimated)

| Source | File | What it provides | Grain |
|---|---|---|---|
| CIHI Pharmaceutical Data Tool — Formulary Coverage | `formulary-coverage-data-tool-data-table-en.xlsx` | DIN, active ingredient, ATC code, brand name, drug type (Brand/Generic), DIN market date, per-province coverage start/end date | DIN × province × drug program, 547,011 rows |
| CIHI Pharmaceutical Data Tool — Reimbursement Policies | `reimbursement-policies-data-tables-en.xlsx` | Free-text description of each province's generic pricing policy, including the pan-Canadian Tiered Pricing Framework percentages where documented | Province × policy category |
| CIHI Pharmaceutical Data Tool — Prescribed Drug Spending | `prescribed-drug-spending-pharm-data-tool-data-tables-en.xlsx` | Total public drug program spending and beneficiary counts | Province × calendar year (2020–2024), all publicly-funded drugs combined |
| Statistics Canada, Table 17-10-0005-01 | `17100005-eng.zip` | Population estimates | Province × year |

The downloaded one-shot source snapshot is preserved in `data/raw/` as XLSX/CSV files from `cihi.ca` and
`statcan.gc.ca` — no manual data entry and no scraping of rendered pages. The StatCan archive is also kept
there and was unpacked to `data/raw/statcan_population.csv` for the pipeline.

**`days_to_coverage`** (coverage_start_date − din_market_date) and **`generic_entrant_rank_in_province`**
(the province-specific order in which each generic DIN was listed, by coverage date) are computed directly
from these real dates. Nothing about the *access speed* side of this dashboard is estimated.

## Modeled data (clearly labeled everywhere it appears)

**`modeled_price_pct_of_brand`** is not an observed price — no public CIHI file contains a drug price or
per-DIN spending figure at any grain finer than "all drugs, one province, one year." It is a lookup driven
by two real inputs (`generic_entrant_rank_in_province`, and an oral-solid-vs-other dosage form heuristic
read from the brand name text) against `data/reference/province_generic_pricing_tiers.csv`, which
transcribes each province's own published generic-pricing-tier percentages from the Reimbursement Policies
file. Two provinces (Newfoundland and Labrador, Prince Edward Island) publish a single flat percentage
regardless of competition; most others publish a staircase (documented explicitly by Alberta and
Saskatchewan: 75%/85% → 50% → 25% oral solid / 35% other) that this project applies uniformly. Quebec
publishes no tiers of its own — its rule is "match the lowest price offered in any other province" — so it
is modeled as tracking the same staircase floor. Yukon publishes no policy at all and is modeled as
following Alberta, per its own stated practice of sourcing from Alberta/BC wholesalers.

Every place this number appears in the dashboard, DAX measure names, and the Power BI build guide, it is
labeled **Modeled**, in an amber badge, distinct from the green **Observed** badge used for real dates.

## What was ruled out (and why)

- **PMPRB Generics360** (international price benchmarking, PMPRB7 comparator countries): last published
  edition found dates to roughly 2014–2016. No current quarterly series in public access.
- **PMPRB annual reports (2023–2024)**: cover patented (brand) medicines only; their own cited data source
  for anything resembling price benchmarking is IQVIA MIDAS, which is proprietary and not published.
- **CIHI Prescribed Drug Spending, Formulary Coverage, Reimbursement Policies, Markup Policies** (all four
  public data-tool files): checked directly in this project. None contain a price or spending figure below
  "province × year, all drugs combined." Formulary Coverage is DIN-level but has no dollar field at all.

## Known data-quality note

About 1.8% of rows in `fact_formulary_access.csv` (56 of 3,073) show a `coverage_start_date` earlier than
the `din_market_date` (negative `days_to_coverage`), most likely administrative re-listing or correction
dates in the source file rather than a true pre-market coverage event. These rows are flagged with
`data_quality_flag = "negative_days_to_coverage"` rather than dropped or clipped. Fourteen rows have a
missing `din_market_date` in the source file and are left null rather than backfilled.

## Molecule selection

Six molecules were selected empirically from the Formulary Coverage file (not preselected), filtered to
active ingredients with a Brand DIN, at least 2 distinct Generic DINs, and presence in most provinces, then
narrowed to a set that spans a mature reference case (statins, ~15 years post-first-generic) and several
molecules with first-generic entry in 2021–2022 (matching the original "generics launched since 2020"
framing). See `data/reference/molecule_loe_context.csv` for the full list with a cited source per molecule.
