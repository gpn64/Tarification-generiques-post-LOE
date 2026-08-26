-- dim_molecule: one row per tracked molecule, with the LOE (loss of exclusivity)
-- narrative and its citation. Pure pass-through of molecule_loe_context, minus
-- active_ingredient_labels (that column is only used internally, to match raw
-- CIHI "active ingredients" spellings to a molecule_group -- see fact_formulary_access.sql).
--
-- Source table: molecule_loe_context (upload of data/bigquery/molecule_loe_context.csv)

CREATE OR REPLACE VIEW `YOUR_PROJECT.YOUR_DATASET.dim_molecule` AS

SELECT
  molecule_group,
  brand_name_ref,
  therapeutic_area,
  loe_narrative,
  loe_source_title,
  loe_source_url
FROM `YOUR_PROJECT.YOUR_DATASET.molecule_loe_context`;
