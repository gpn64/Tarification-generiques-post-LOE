-- fact_formulary_access: DIN x province grain. For each generic/brand DIN listed
-- in a province, when it hit the market vs. when coverage started, how many
-- generics had already entered ahead of it, and (a modeled estimate of) its
-- price as a % of the brand price under that province's pricing tiers.
--
-- This replaces build_fact_formulary_access.py + build_price_model.py. Every
-- step below is commented with which real-world thing it's doing and why --
-- see docs/sources.md for the full methodology writeup (observed vs. modeled).
--
-- Source tables:
--   formulary_coverage (upload of data/bigquery/formulary_coverage.csv, ~547k rows)
--   molecule_loe_context (upload of data/bigquery/molecule_loe_context.csv)
--   province_generic_pricing_tiers (upload of data/bigquery/province_generic_pricing_tiers.csv)

CREATE OR REPLACE VIEW `YOUR_PROJECT.YOUR_DATASET.fact_formulary_access` AS

WITH molecule_map AS (
  -- molecule_loe_context.active_ingredient_labels packs every raw CIHI spelling
  -- of a molecule's active ingredient into one semicolon-separated string (e.g.
  -- sitagliptin has 5 different salt-form names in the raw data) -- unpack that
  -- into one row per (spelling, molecule_group) so we can join on it below.
  SELECT
    TRIM(label) AS active_ingredients,
    molecule_group
  FROM `YOUR_PROJECT.YOUR_DATASET.molecule_loe_context`,
  UNNEST(SPLIT(active_ingredient_labels, ';')) AS label
),

molecules_only AS (
  -- Inner join keeps only rows matching one of our 6 tracked molecules --
  -- ~547k raw rows down to a few thousand.
  SELECT
    m.molecule_group,
    f.active_ingredients AS active_ingredient,
    f.atc5_code,
    f.atc5_description,
    f.atc4_code,
    f.atc4_description,
    f.din,
    f.brand_name,
    f.drug_type,
    f.din_market_date,
    f.jurisdiction AS province,
    f.coverage_start_date
  FROM `YOUR_PROJECT.YOUR_DATASET.formulary_coverage` AS f
  INNER JOIN molecule_map AS m
    ON f.active_ingredients = m.active_ingredients
),

deduped AS (
  -- A DIN can be listed under several drug programs in the same province
  -- (e.g. Seniors Plan, Income Support Plan), each with its own coverage
  -- date. We only care about the earliest coverage in that province, so
  -- collapse to one row per DIN x province with MIN(coverage_start_date).
  SELECT
    molecule_group,
    active_ingredient,
    atc5_code,
    atc5_description,
    atc4_code,
    atc4_description,
    din,
    brand_name,
    drug_type,
    din_market_date,
    province,
    MIN(coverage_start_date) AS coverage_start_date
  FROM molecules_only
  GROUP BY
    molecule_group, active_ingredient, atc5_code, atc5_description,
    atc4_code, atc4_description, din, brand_name, drug_type,
    din_market_date, province
),

with_derived_fields AS (
  SELECT
    *,
    -- Dosage form isn't a real column in the CIHI data -- inferred from the
    -- brand name text. Tokens like "inj"/"patch"/"cream" win if present;
    -- everything else (including tab/cap matches) defaults to Oral solid,
    -- since most retail generics in this dataset are oral solids anyway.
    CASE
      WHEN REGEXP_CONTAINS(LOWER(brand_name), r'inj|sol|patch|syrup|cream|gel|susp|spray|drop')
        THEN 'Other'
      ELSE 'Oral solid'
    END AS dosage_form_group,
    DATE_DIFF(coverage_start_date, din_market_date, DAY) AS days_to_coverage
  FROM deduped
),

generic_ranks AS (
  -- The order in which each Generic DIN was first listed within its
  -- molecule x province, by coverage date -- e.g. the 2nd generic to enter
  -- Alberta for atorvastatin gets rank 2. Brand rows aren't part of this
  -- ordering at all (see WHERE below); they get rank 0 further down.
  SELECT
    din,
    province,
    DENSE_RANK() OVER (
      PARTITION BY molecule_group, province
      ORDER BY coverage_start_date
    ) AS rank_among_generics
  FROM with_derived_fields
  WHERE drug_type = 'Generic'
),

with_rank AS (
  SELECT
    d.*,
    COALESCE(gr.rank_among_generics, 0) AS generic_entrant_rank_in_province
  FROM with_derived_fields AS d
  LEFT JOIN generic_ranks AS gr
    ON d.din = gr.din AND d.province = gr.province
)

SELECT
  w.molecule_group,
  w.active_ingredient,
  w.atc5_code,
  w.atc5_description,
  w.atc4_code,
  w.atc4_description,
  w.din,
  w.brand_name,
  w.drug_type,
  w.din_market_date,
  w.province,
  w.coverage_start_date,
  w.dosage_form_group,
  w.days_to_coverage,
  -- ~2% of rows show coverage starting before the DIN's market date -- a real
  -- quirk in the source data (re-listings/administrative date corrections),
  -- not a computation error here. Flagged rather than dropped; see docs/sources.md.
  IF(w.days_to_coverage < 0, 'negative_days_to_coverage', '') AS data_quality_flag,
  w.generic_entrant_rank_in_province,
  -- Modeled price overlay -- NOT an observed price (no public CIHI file has one
  -- at this grain). Driven by generic_entrant_rank_in_province and
  -- dosage_form_group against the province's documented pricing tiers.
  -- Brand rows are always the 100% reference price.
  CASE
    WHEN w.drug_type != 'Generic' THEN 100.0
    WHEN w.generic_entrant_rank_in_province <= 1 THEN tiers.tier1_pct
    WHEN w.generic_entrant_rank_in_province = 2 THEN tiers.tier2_pct
    WHEN w.dosage_form_group = 'Oral solid' THEN tiers.tier3_oral_solid_pct
    ELSE tiers.tier3_other_pct
  END AS modeled_price_pct_of_brand,
  IF(w.drug_type = 'Generic', 'Modeled (policy-tier based, not observed)', 'Reference (100%)') AS price_value_type
FROM with_rank AS w
LEFT JOIN `YOUR_PROJECT.YOUR_DATASET.province_generic_pricing_tiers` AS tiers
  ON w.province = tiers.province;
