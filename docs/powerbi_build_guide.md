# Power BI build guide

Claude Code can't drive Power BI Desktop directly (it's a binary `.pbix` file behind a GUI), so this is a
build spec, not a build script. It mirrors the structure and layout decisions already made and tested in
`dashboard/index.html` — treat that file as the working prototype/spec to replicate, not a separate design.

## 1. Get data

Import the four files in `data/processed/` (CSV, "Data" experience, not DirectQuery — this is a small,
static dataset). Set data types on import: `din_market_date`, `coverage_start_date` as Date;
`days_to_coverage`, `generic_entrant_rank_in_province` as Whole Number; `modeled_price_pct_of_brand` as
Decimal Number.

## 2. Model

Star schema, single-direction relationships:
- `dim_molecule[molecule_group]` 1 → * `fact_formulary_access[molecule_group]`
- `dim_province[province]` 1 → * `fact_formulary_access[province]`
- `dim_province[province]` 1 → * `dim_spending_context[province]`

Add the measures from `dax_measures.md`.

## 3. Page layout (two focused pages)

The HTML prototype contains several analytical views, but placing every view on one Power BI canvas makes
the report difficult to scan. Use two focused pages instead: an executive overview for the main story and
a detail page for pricing and timing analysis. Keep no more than six primary visuals on either page.

### Page 1 — Executive Overview

**Filter bar** (top, ~60px): a molecule slicer styled as buttons/chips (Slicer visual, "Tile" layout),
single-select, one tile per molecule from `dim_molecule[molecule_group]`.

**Molecule context card** (below filter bar): a Card or multi-row card bound to
`dim_molecule[loe_narrative]`, `[brand_name_ref]`, `[therapeutic_area]`; a hyperlink text box for
`[loe_source_url]`. This is the "single source of truth" panel a recruiter reads first — don't let it get
crowded out by charts.

**KPI row** (4 cards): `[Avg Days to Coverage (Observed)]`, a combo card showing
`[Fastest Province Days]` vs `[Slowest Province Days]`, `[Generic Manufacturer Count (Observed)]`,
`[Modeled Price at 3rd Generic Entrant (%)]`. Tag the last one visually (amber) as Modeled; the first
three green as Observed — see the tag convention in `dax_measures.md`.

**Core chart area** (below KPIs):
1. Horizontal bar chart — Province on Y axis, `[Avg Days to Coverage (Observed)]` on X, sorted ascending.
   Sequential blue conditional formatting driven by value (Format → Data colors → Diverging = off,
   use a rules-based color scale).
2. Matrix (or a Power BI "table heatmap" via conditional formatting) — Province (rows) × Molecule (columns
   from `dim_molecule[molecule_group]` pivoted), values = `[Avg Days to Coverage (Observed)]`, background
   color scale applied.

**Key insights** (bottom, full-width): three concise text boxes or a narrative visual based on the real
numbers in `docs/key_insights.md`. Keep only the highest-signal findings on this page. Use the same
Observed/Modeled distinction as the HTML version.

### Page 2 — Pricing & Timing Detail

Reuse the molecule slicer and context card at the top, but omit the four-card KPI row unless additional
space is available. Add these analytical visuals:

1. Line chart, step interpolation if available (or a stepped area) — X = `generic_entrant_rank_in_province`
   (filtered to Generic rows, filtered to 4 focus provinces: Saskatchewan, Alberta, Ontario, Quebec),
   Y = `modeled_price_pct_of_brand`, Legend = province. Label this chart's title with "Modeled" explicitly.
2. Line chart — X = `fact_formulary_access[months_since_first_generic]`, Y = a running count of
   distinct DINs (a cumulative-total quick measure), Legend = `molecule_group`, capped to a 24-month
   window via a visual-level filter. The calculated column uses the `DATEDIFF` expression already defined
   in the model.

**Spending context** (secondary, full-width strip): line chart, X = year, Y =
`[Public Spending per Capita (Observed, macro)]`, Legend = province (same 4 focus provinces), title
explicitly states "all publicly-funded drugs, not generic-specific."

Move lower-priority metrics such as `Sandoz Avg Entrant Rank (Observed)`, `Fastest vs Slowest Gap (x)` and
`Data Quality Flag Count` into report-page tooltips or a compact detail table instead of giving each one a
dedicated visual.

## 4. Interactions

Set the molecule slicer to cross-filter the context card and all molecule-level visuals on both pages.
Keep the spending-context strip molecule-independent, since it is macro data. Use page navigation buttons
or tabs to move between `Executive Overview` and `Pricing & Timing Detail`.

## 5. Import the theme

Import `powerbi/post_loe_theme.json` from View → Themes → Browse for themes. It carries over the HTML
dashboard's light ivory surfaces, blue accent, fixed categorical series colors, and text class typography.
Apply card borders, KPI-specific typography, and the green/amber Observed/Modeled distinction to the
relevant visuals after import, since these settings depend on the visual type and measure being used.

## 6. Style

Match the HTML dashboard's palette (`dashboard/index_template.html`, CSS custom properties at the top) if
you want visual continuity for a portfolio pairing: accent blue `#2A78D6`, categorical series in the fixed
order documented there, green `#0CA30C` / amber `#FAB219` for Observed/Modeled tags. Power BI theme JSON
encodes the base palette directly; use the custom visual formatting pane for any visual-specific overrides.
