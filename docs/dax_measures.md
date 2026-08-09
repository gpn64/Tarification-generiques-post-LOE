# DAX measures

For building the Power BI version from `data/processed/*.csv` (see `powerbi_build_guide.md` for page
layout). Import the four CSVs as tables, relate `fact_formulary_access[molecule_group]` →
`dim_molecule[molecule_group]` and `fact_formulary_access[province]` → `dim_province[province]` /
`dim_spending_context[province]` (single-direction, one-to-many from the dimensions).

`dim_molecule` now covers 440 molecules, `is_featured = TRUE` for the 6 with a sourced narrative. Add a
report-level filter or slicer on `is_featured` if you want a page that mirrors the HTML dashboard's default
view (6 featured only) rather than all 440.

Measures are grouped to match the "Observed" vs "Modeled" split used throughout the dashboard — keep that
distinction in the measure names, not just a comment, so it survives into the visual and tooltip labels.

```dax
-- ============ Observed ============

Avg Days to Coverage (Observed) =
AVERAGEX (
    FILTER ( fact_formulary_access, fact_formulary_access[drug_type] = "Generic" ),
    fact_formulary_access[days_to_coverage]
)

Median Days to Coverage (Observed) =
MEDIANX (
    FILTER ( fact_formulary_access, fact_formulary_access[drug_type] = "Generic" ),
    fact_formulary_access[days_to_coverage]
)

Fastest Province Days =
MINX (
    VALUES ( dim_province[province] ),
    CALCULATE ( [Avg Days to Coverage (Observed)] )
)

Slowest Province Days =
MAXX (
    VALUES ( dim_province[province] ),
    CALCULATE ( [Avg Days to Coverage (Observed)] )
)

Fastest vs Slowest Gap (x) =
DIVIDE ( [Slowest Province Days], [Fastest Province Days] )

Generic DIN Count (Observed) =
CALCULATE (
    DISTINCTCOUNT ( fact_formulary_access[din] ),
    fact_formulary_access[drug_type] = "Generic"
)

Generic Manufacturer Count (Observed) =
CALCULATE (
    DISTINCTCOUNT ( fact_formulary_access[brand_name] ),
    fact_formulary_access[drug_type] = "Generic"
)
-- Note: this counts distinct product listings, not deduplicated manufacturer names;
-- for a true manufacturer count, extract the first token of brand_name in Power Query first.

Sandoz Avg Entrant Rank (Observed) =
CALCULATE (
    AVERAGE ( fact_formulary_access[generic_entrant_rank_in_province] ),
    fact_formulary_access[drug_type] = "Generic",
    CONTAINSSTRING ( fact_formulary_access[brand_name], "Sandoz" )
)

Public Spending per Capita (Observed, macro) =
AVERAGE ( dim_spending_context[public_spending_per_capita] )
-- Not generic-specific: label any visual using this "all publicly-funded drugs" in its title.

-- ============ Modeled ============

Modeled Price at 3rd Generic Entrant (%) =
AVERAGEX (
    FILTER (
        fact_formulary_access,
        fact_formulary_access[generic_entrant_rank_in_province] = 3
    ),
    fact_formulary_access[modeled_price_pct_of_brand]
)

Modeled Price, Current Selection (%) =
IF (
    HASONEVALUE ( fact_formulary_access[drug_type] ) || ISFILTERED ( fact_formulary_access[din] ),
    AVERAGE ( fact_formulary_access[modeled_price_pct_of_brand] ),
    BLANK ()
)

-- ============ Utility ============

Data Quality Flag Count =
CALCULATE (
    COUNTROWS ( fact_formulary_access ),
    fact_formulary_access[data_quality_flag] = "negative_days_to_coverage"
)

-- Page 2 (Featured Deep-Dive) can be reached via drillthrough for any of the 440
-- molecules, not just the 6 with a sourced narrative. These two measures swap in a
-- fallback so the context card never just renders blank -- see powerbi_build_guide.md.

Narrative Display =
IF (
    ISBLANK ( SELECTEDVALUE ( dim_molecule[loe_narrative] ) ),
    "No sourced launch narrative researched yet for this molecule -- it qualified automatically (>=2 generic manufacturers, listed in most provinces) from the same CIHI Formulary Coverage file as the 6 featured molecules. The chart data is exactly as real.",
    SELECTEDVALUE ( dim_molecule[loe_narrative] )
)

Has Sourced Narrative =
NOT ISBLANK ( SELECTEDVALUE ( dim_molecule[loe_narrative] ) )
-- Bind the source-URL hyperlink box's visibility to this measure (visual-level filter,
-- or a bookmark trigger) so it disappears rather than showing a dead link.
```

## Formatting rules to carry over

- Any card, axis title, or tooltip built from a `(Modeled)` measure gets the amber "Modeled" tag used in
  the HTML dashboard — Power BI: a text card with conditional formatting, or a data label suffix.
- Any card, axis title, or tooltip built from an `(Observed)` measure gets the green "Observed" tag.
- Never blend an Observed and a Modeled figure into the same visual without both tags visible.
