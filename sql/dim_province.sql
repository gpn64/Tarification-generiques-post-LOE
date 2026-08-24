-- dim_province: each province's generic pricing tier policy plus its most recent
-- population figure (used for per-capita calculations elsewhere).
--
-- Source tables:
--   province_generic_pricing_tiers (upload of data/bigquery/province_generic_pricing_tiers.csv)
--   statcan_population (StatCan table 17-10-0005-01, all years/provinces/age groups/genders)

CREATE OR REPLACE VIEW `YOUR_PROJECT.YOUR_DATASET.dim_province` AS

WITH latest_population_year AS (
  -- statcan_population has decades of history -- we only want the single most
  -- recent year, and only the "all ages, both genders" total row per province.
  SELECT MAX(ref_date) AS latest_year
  FROM `YOUR_PROJECT.YOUR_DATASET.statcan_population`
  WHERE gender = 'Total - gender'
    AND age_group = 'All ages'
),

population_latest AS (
  SELECT
    p.geo AS province,
    p.value AS population,
    p.ref_date AS population_ref_year
  FROM `YOUR_PROJECT.YOUR_DATASET.statcan_population` AS p
  CROSS JOIN latest_population_year AS y
  WHERE p.gender = 'Total - gender'
    AND p.age_group = 'All ages'
    AND p.ref_date = y.latest_year
)

-- LEFT JOIN so a province is never silently dropped if its population row is
-- missing -- check for population IS NULL after any refresh of statcan_population.
SELECT
  tiers.province,
  tiers.tier_model,
  tiers.tier1_pct,
  tiers.tier2_pct,
  tiers.tier3_oral_solid_pct,
  tiers.tier3_other_pct,
  tiers.policy_source_quote,
  tiers.notes,
  pop.population,
  pop.population_ref_year
FROM `YOUR_PROJECT.YOUR_DATASET.province_generic_pricing_tiers` AS tiers
LEFT JOIN population_latest AS pop
  ON tiers.province = pop.province;
