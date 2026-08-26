-- dim_spending_context: total public drug spending and beneficiary counts per
-- province x year, with population added so we can compute spending per capita.
-- All figures here are observed (CIHI/StatCan totals) -- nothing modeled.
--
-- Source tables:
--   prescribed_drug_spending (upload of data/bigquery/prescribed_drug_spending.csv)
--   statcan_population (StatCan table 17-10-0005-01)

CREATE OR REPLACE VIEW `YOUR_PROJECT.YOUR_DATASET.dim_spending_context` AS

WITH spending AS (
  SELECT
    calendar_year AS year,
    jurisdiction AS province,
    total_public_drug_program_spending_millions AS total_public_spending_millions,
    total_number_of_active_beneficiaries AS total_beneficiaries
  FROM `YOUR_PROJECT.YOUR_DATASET.prescribed_drug_spending`
),

population_by_year AS (
  SELECT
    ref_date AS year,
    geo AS province,
    value AS population
  FROM `YOUR_PROJECT.YOUR_DATASET.statcan_population`
  WHERE gender = 'Total - gender'
    AND age_group = 'All ages'
)

SELECT
  s.year,
  s.province,
  s.total_public_spending_millions,
  s.total_beneficiaries,
  p.population,
  -- SAFE_DIVIDE returns NULL instead of erroring out if population is 0 or
  -- missing for a given province/year, rather than failing the whole view.
  SAFE_DIVIDE(s.total_public_spending_millions * 1000000, p.population) AS public_spending_per_capita
FROM spending AS s
LEFT JOIN population_by_year AS p
  ON s.year = p.year AND s.province = p.province;
