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

## 3. Page layout (one page, matches the HTML dashboard)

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

**Chart grid** (2×2 below KPIs):
1. Horizontal bar chart — Province on Y axis, `[Avg Days to Coverage (Observed)]` on X, sorted ascending.
   Sequential blue conditional formatting driven by value (Format → Data colors → Diverging = off,
   use a rules-based color scale).
2. Matrix (or a Power BI "table heatmap" via conditional formatting) — Province (rows) × Molecule (columns
   from `dim_molecule[molecule_group]` pivoted), values = `[Avg Days to Coverage (Observed)]`, background
   color scale applied.
3. Line chart, step interpolation if available (or a stepped area) — X = `generic_entrant_rank_in_province`
   (filtered to Generic rows, filtered to 4 focus provinces: Saskatchewan, Alberta, Ontario, Quebec),
   Y = `modeled_price_pct_of_brand`, Legend = province. Label this chart's title with "Modeled" explicitly.
4. Line chart — X = months since first generic (add a calculated column:
   `DATEDIFF(CALCULATE(MIN(fact_formulary_access[din_market_date]), ALLEXCEPT(fact_formulary_access, fact_formulary_access[molecule_group])), fact_formulary_access[din_market_date], MONTH)`,
   Y = running count of distinct DINs (a cumulative-total quick measure), Legend = molecule_group, capped
   to a 24-month window via a visual-level filter.

**Spending context** (full-width strip below the grid): line chart, X = year, Y =
`[Public Spending per Capita (Observed, macro)]`, Legend = province (same 4 focus provinces), title
explicitly states "all publicly-funded drugs, not generic-specific."

**Key insights** (bottom, full-width): 3–4 text boxes or a "Key Influencers"/narrative visual — don't
auto-generate this with Power BI's built-in Q&A insights; write it from the real numbers in
`docs/key_insights.md`, mirroring the same Observed/Modeled distinction used in the HTML version's insight
cards (border color or icon by type).

## 4. Interactions

Set the molecule slicer to cross-filter all visuals except the spending-context strip (which should stay
molecule-independent, since it's macro data) — Format → Edit interactions.

## 5. Style

Match the HTML dashboard's palette (`dashboard/index_template.html`, CSS custom properties at the top) if
you want visual continuity for a portfolio pairing: accent blue `#2A78D6`, categorical series in the fixed
order documented there, green `#0CA30C` / amber `#FAB219` for Observed/Modeled tags. Power BI theme JSON
can encode this directly (View → Themes → Customize current theme, or import a theme file built from these
hex values).
