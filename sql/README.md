# SQL pipeline (BigQuery)

Each file in [`views/`](views/) is one `CREATE OR REPLACE VIEW` statement; together they build the star
schema documented in `docs/data_dictionary.md`, computed live on top of the raw tables in BigQuery. There's
no separate extraction/transformation layer: the raw snapshot is uploaded as-is (see `scripts/export_raw_to_bigquery.py`)
and every join/business rule lives directly in these views.

## Setup

1. Convert the raw + reference CSVs and upload them as BigQuery tables (see the main
   README and `scripts/export_raw_to_bigquery.py`): `formulary_coverage`,
   `reimbursement_policies`, `prescribed_drug_spending`, `statcan_population`,
   `molecule_loe_context`, `province_generic_pricing_tiers`.

   `molecule_loe_context` and `reimbursement_policies` are all-text tables --
   BigQuery's schema autodetect can't tell their header row from a data row (every
   column looks like the same STRING type) and will name the columns
   `string_field_0`, `string_field_1`, etc. instead. Turn off Auto detect, use "Edit
   as text" to paste the schema manually, and set "Header rows to skip" to 1. See the
   column list in `docs/data_dictionary.md` / the CSV header row for the field names.

2. In each `.sql` file in `views/`, replace `` `YOUR_PROJECT.YOUR_DATASET` `` with your
   actual project ID and dataset (find & replace).

3. Run all four `CREATE OR REPLACE VIEW` statements in BigQuery Studio. Order doesn't
   matter -- none of these views depend on each other, only on the raw/reference
   tables from step 1.

4. In Power BI: Get Data → Google BigQuery → select the four views like normal tables
   (Import mode).

## Files

| File | Produces | Depends on (BigQuery tables) |
|---|---|---|
| `views/dim_molecule.sql` | `dim_molecule` | `molecule_loe_context` |
| `views/dim_province.sql` | `dim_province` | `province_generic_pricing_tiers`, `statcan_population` |
| `views/dim_spending_context.sql` | `dim_spending_context` | `prescribed_drug_spending`, `statcan_population` |
| `views/fact_formulary_access.sql` | `fact_formulary_access` | `formulary_coverage`, `molecule_loe_context`, `province_generic_pricing_tiers` |

## Re-running after a raw data refresh

If `data/raw/` is ever refreshed with a newer CIHI/StatCan pull: re-run
`scripts/export_raw_to_bigquery.py`, re-upload the changed CSVs to their BigQuery
tables (replacing the existing table contents), then re-run the four
`CREATE OR REPLACE VIEW` statements -- or just leave them, since a view re-executes
its query on every read and doesn't need to be manually refreshed after the
underlying tables change. Power BI still needs its own refresh to pick up the change.
