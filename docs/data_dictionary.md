# Data dictionary

Star schema computed live in BigQuery by the views in `sql/` (`fact_formulary_access.sql`,
`dim_molecule.sql`, `dim_province.sql`, `dim_spending_context.sql` — see `sql/README.md` for setup),
queried directly by Power BI. See `docs/sources.md` for what's observed vs. modeled.

## `fact_formulary_access`

Grain: one row per DIN × province (earliest coverage date across all "Drug program" rows within that
province).

| Column | Type | Observed/Modeled | Description |
|---|---|---|---|
| `molecule_group` | text | — | Normalized molecule name (groups multiple salt-form labels, e.g. Sitagliptin) |
| `active_ingredient` | text | Observed | Raw CIHI "Active ingredients" label, including salt form |
| `atc5_code`, `atc5_description`, `atc4_code`, `atc4_description` | text | Observed | WHO ATC classification |
| `din` | number | Observed | Drug Identification Number (Health Canada) |
| `brand_name` | text | Observed | Product name as listed by the province, includes manufacturer prefix for generics |
| `drug_type` | text | Observed | `Brand` or `Generic` |
| `din_market_date` | date | Observed | National date the DIN first appears in the source file |
| `province` | text | Observed | One of 11 provinces/territories present in the Formulary Coverage file (no Nunavut/NWT — likely served via NIHB rather than a distinct provincial formulary) |
| `coverage_start_date` | date | Observed | Earliest formulary coverage start date in that province, across all drug programs |
| `dosage_form_group` | text | Observed (derived) | `Oral solid` or `Other`, keyword-matched from `brand_name` |
| `days_to_coverage` | integer | Observed (derived) | `coverage_start_date − din_market_date`, in days |
| `data_quality_flag` | text | — | `negative_days_to_coverage` if the above is negative; blank otherwise |
| `generic_entrant_rank_in_province` | integer | Observed (derived) | Dense rank of this generic DIN's `coverage_start_date` among all generics of the same `molecule_group` in that province. `0` for Brand rows. |
| `modeled_price_pct_of_brand` | number | **Modeled** | Price as % of brand, looked up from `generic_entrant_rank_in_province` + `dosage_form_group` against that province's tier table. `100` for Brand rows. |
| `price_value_type` | text | — | `"Reference (100%)"` or `"Modeled (policy-tier based, not observed)"` |

## `dim_molecule`

One row per tracked molecule. `molecule_group`, `brand_name_ref`, `therapeutic_area`, `loe_narrative`
(the sourced context shown in the dashboard), `loe_source_title`, `loe_source_url`.

## `dim_province`

One row per province. `province`, `tier_model` (`flat` or `staircase`), `tier1_pct`, `tier2_pct`,
`tier3_oral_solid_pct`, `tier3_other_pct`, `policy_source_quote` (verbatim from CIHI Reimbursement
Policies), `notes` (modeling assumptions), `population`, `population_ref_year`.

## `dim_spending_context`

One row per province × year (2020–2024). `total_public_spending_millions`, `total_beneficiaries`,
`population`, `public_spending_per_capita`. **All publicly-funded drugs combined — not specific to the six
tracked generics.** Included as macro context only.

## Reference (curated, not derived) inputs

Hand-curated CSVs in `data/reference/`, uploaded to BigQuery as the `molecule_loe_context` and
`province_generic_pricing_tiers` tables (via `scripts/export_raw_to_bigquery.py` → `data/bigquery/`):

- `molecule_loe_context` — the 6 selected molecules with sourced narrative
- `province_generic_pricing_tiers` — the province pricing-tier lookup table
