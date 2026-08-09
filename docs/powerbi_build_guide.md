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

## 3. Two pages, not one

Power BI doesn't have a lightweight equivalent to the HTML dashboard's free-text search box — a slicer
with 440 tile options is unusable. Split what the HTML version does in a single page across two Power BI
pages instead, connected by **Drillthrough**:

- **Page 1 — All Molecules**: the exploration layer. Every one of the 440 tracked molecules, browsable and
  sortable, no per-province chart clutter. This is where someone finds something interesting.
- **Page 2 — Featured Deep-Dive**: the narrative layer. What the single-page HTML dashboard already does —
  6 quick-select chips, sourced context card, the full chart set. Reachable either directly (browsing the
  6 featured) or by drilling through from Page 1 with any of the 440 as the filter context.

### Page 1 — All Molecules

**Header KPI strip** (3 cards): total molecules tracked (`DISTINCTCOUNT(dim_molecule[molecule_group])` =
440), featured count (`CALCULATE([...], dim_molecule[is_featured] = TRUE)` = 6), overall
`[Avg Days to Coverage (Observed)]` across everything.

**Table or Matrix** (left ~60% of the page): one row per molecule —
`dim_molecule[molecule_group]`, `[n_generic_dins]`, `[n_provinces]`, `[earliest_generic_date]`,
`[Avg Days to Coverage (Observed)]`, and `is_featured` rendered as a star/icon via conditional formatting
(a text rule: `★` when TRUE, blank otherwise) rather than a raw TRUE/FALSE column. Sort by
`n_generic_dins` descending by default — that surfaces the molecules with the richest generic competition
first (olanzapine, quetiapine, pregabalin, etc.), which tend to make the most legible charts on Page 2.
Add a search box (the built-in Slicer visual set to "Between"/text search on `molecule_group`, or the
Q&A visual) above the table.

**Scatter chart** (right ~40%): X = `[n_generic_dins]`, Y = `[Avg Days to Coverage (Observed)]`,
details = `molecule_group`, size = `[n_provinces]`. Use `is_featured` as the legend/color field (two
colors: featured vs not) so the 6 stand out visually against the other 434 — this is the same "spot-check
the pattern replicates beyond the featured 6" argument made in `docs/key_insights.md` §5, made visual.

**Drillthrough setup**: Format page 1's table/matrix and scatter with a Drillthrough action to Page 2,
passing `dim_molecule[molecule_group]` as the drillthrough filter field (Page 2 needs a Drillthrough filter
well containing that field). Right-click any row or point → "Drill through" → Page 2, pre-filtered to that
molecule.

### Page 2 — Featured Deep-Dive

This is the same page the original single-page design described — unchanged in content, except it now also
has to work when it *arrives* via drillthrough for one of the 434 non-featured molecules, not just when
browsed directly via the 6 chips.

**Filter bar** (top, ~60px): a molecule slicer styled as buttons/chips (Slicer visual, "Tile" layout),
single-select, filtered to `dim_molecule[is_featured] = TRUE` for the 6 tiles. This slicer drives direct
browsing; a drillthrough from Page 1 overrides it with whatever molecule was clicked, same as the HTML
version's search box overriding the featured chips.

**Molecule context card** (below filter bar): a Card or multi-row card bound to `[Narrative Display]`
(not the raw `loe_narrative` column — see `dax_measures.md`, which swaps in a fallback string for
non-featured molecules arriving via drillthrough), `[brand_name_ref]`, `[therapeutic_area]`; a hyperlink
text box for `[loe_source_url]`, hidden when `[Has Sourced Narrative]` is FALSE (visual-level filter or
bookmark) so it never shows a dead link.

**KPI row** (4 cards): `[Avg Days to Coverage (Observed)]`, a combo card showing
`[Fastest Province Days]` vs `[Slowest Province Days]`, `[Generic Manufacturer Count (Observed)]`,
`[Modeled Price at 3rd Generic Entrant (%)]`. Tag the last one visually (amber) as Modeled; the first
three green as Observed — see the tag convention in `dax_measures.md`. These work identically for
featured and non-featured molecules; nothing here depends on the sourced narrative.

**Chart grid** (2×2 below KPIs):
1. Horizontal bar chart — Province on Y axis, `[Avg Days to Coverage (Observed)]` on X, sorted ascending.
   Sequential blue conditional formatting driven by value (Format → Data colors → Diverging = off,
   use a rules-based color scale).
2. Matrix (or a Power BI "table heatmap" via conditional formatting) — Province (rows) × Molecule (columns
   from `dim_molecule[molecule_group]` pivoted), values = `[Avg Days to Coverage (Observed)]`, background
   color scale applied. **Keep this filtered to the 6 featured molecules** (a visual-level filter on
   `is_featured = TRUE`) regardless of drillthrough context — same reasoning as the HTML heatmap: a
   440-column grid isn't readable, so this one visual stays scoped even when the rest of the page follows
   a drillthrough molecule.
3. Line chart, step interpolation if available (or a stepped area) — X = `generic_entrant_rank_in_province`
   (filtered to Generic rows, filtered to 4 focus provinces: Saskatchewan, Alberta, Ontario, Quebec),
   Y = `modeled_price_pct_of_brand`, Legend = province. Label this chart's title with "Modeled" explicitly.
   This one *does* follow the drillthrough molecule.
4. Line chart — X = months since first generic (add a calculated column:
   `DATEDIFF(CALCULATE(MIN(fact_formulary_access[din_market_date]), ALLEXCEPT(fact_formulary_access, fact_formulary_access[molecule_group])), fact_formulary_access[din_market_date], MONTH)`,
   Y = running count of distinct DINs (a cumulative-total quick measure), Legend = molecule_group, capped
   to a 24-month window via a visual-level filter. Same as the matrix above: base the 6 legend lines on a
   visual-level `is_featured = TRUE` filter, and let the drillthrough molecule add itself as a 7th
   highlighted line only if it isn't already one of the 6 (an extra visual, conditionally shown, is the
   simplest way to reproduce the HTML version's behavior here).

**Spending context** (full-width strip below the grid): line chart, X = year, Y =
`[Public Spending per Capita (Observed, macro)]`, Legend = province (same 4 focus provinces), title
explicitly states "all publicly-funded drugs, not generic-specific." Molecule-independent — don't let it
follow the drillthrough filter.

**Key insights** (bottom, full-width): 3–4 text boxes or a "Key Influencers"/narrative visual — don't
auto-generate this with Power BI's built-in Q&A insights; write it from the real numbers in
`docs/key_insights.md`, mirroring the same Observed/Modeled distinction used in the HTML version's insight
cards (border color or icon by type). These are pooled across the 6 featured molecules specifically (see
the scoping note at the top of `docs/key_insights.md`) — don't let them silently recompute against
whatever molecule the page is currently drilled into.

Add the built-in **Back button** (Insert → Buttons → Back, auto-configured for drillthrough pages) near
the top of Page 2 so a visitor who arrived via drillthrough can return to the full molecule list.

## 4. Interactions

On Page 2, set the molecule slicer to cross-filter all visuals except the spending-context strip and the
featured-only matrix/timeline (which should stay as described above) — Format → Edit interactions.

## 5. Style

Match the HTML dashboard's palette (`dashboard/index_template.html`, CSS custom properties at the top) if
you want visual continuity for a portfolio pairing: accent blue `#2A78D6`, categorical series in the fixed
order documented there, green `#0CA30C` / amber `#FAB219` for Observed/Modeled tags. Power BI theme JSON
can encode this directly (View → Themes → Customize current theme, or import a theme file built from these
hex values).
