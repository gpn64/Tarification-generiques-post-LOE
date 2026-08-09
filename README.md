# Post-LOE Generic Access & Pricing — Canada

How fast does a Canadian province actually list a new generic drug after patent expiry — and what does
that speed imply for price under each province's own pricing rules? Built as a portfolio project targeting
BI Excellence Commercial / generics work, using entirely public Canadian health data.

**[Live interactive dashboard →](dashboard/index.html)** (open locally, or see below to publish it)

## Why this exists, and why it isn't the project I started building

The original brief was a generic-price-erosion dashboard: track % of brand price by molecule and province,
quarterly, since 2020. I downloaded and inspected all four CIHI Pharmaceutical Data Tool files directly
before writing a line of pipeline code, and none of them — Formulary Coverage, Reimbursement Policies,
Prescribed Drug Spending, Markup Policies — contain a price or spending figure below "province × year, all
drugs combined." That data isn't quietly hard to find; it isn't public.

What *is* public, and DIN-level: the Formulary Coverage file has the real date each generic drug hit the
market nationally and the real date each province added it to a public formulary — 547,011 rows, going
back decades. That's a different, and arguably more defensible, question: not "what's the price," but
"how fast does access actually happen, and how much does that vary by province." The pricing layer is
still here, but it's explicitly modeled from each province's own published pricing-tier rules rather than
presented as an observed number — labeled as such everywhere it shows up.

Full writeup of what was tested, what didn't pan out, and why: [`docs/sources.md`](docs/sources.md).

## What's here

- **`scripts/`** — the pipeline. Downloads the 4 CIHI files + StatCan population directly from their
  source, shortlists every molecule with usable generic-competition data (440 of them), builds the
  fact/dimension tables, applies the price model, exports a clean star schema.
- **`data/reference/`** — the curated + automatic inputs: 6 molecules with a sourced launch citation each
  (`molecule_loe_context.csv`), the automatic 440-molecule shortlist that grew out of generalizing that
  same grouping rule (`molecule_shortlist_broad.csv`), and each province's generic-pricing-tier rule
  (transcribed from CIHI, with the source quote kept alongside).
- **`data/processed/`** — the star schema output (`fact_formulary_access.csv` + 3 dimension tables), ready
  to import into Power BI or anything else. Covers all 440 molecules, not just the featured 6.
- **`dashboard/index.html`** — a self-contained interactive dashboard (no build step, no external
  requests) built directly on the star schema. 6 featured molecules as quick-select chips (each with a
  sourced launch story), or search any of the 440. Every chart and KPI updates, including the Key Insights
  section, which is computed live rather than hardcoded.
- **`docs/`** — data dictionary, DAX measures + a Power BI page-by-page build guide (this repo produces the
  data and a working HTML prototype; Power BI Desktop itself has to be driven by hand), key insights with
  the numbers behind them, and the full sources/methodology writeup.

## Running the pipeline

```bash
pip install -r requirements.txt
python scripts/download_sources.py          # pulls data/raw/*.xlsx + population data
python scripts/shortlist_molecules.py        # writes data/reference/molecule_shortlist_broad.csv (440 molecules)
python scripts/build_fact_formulary_access.py
python scripts/build_price_model.py
python scripts/export_star_schema.py         # writes data/processed/*.csv
python scripts/build_dashboard_data.py       # aggregates for the dashboard, writes dashboard/data.json
python scripts/assemble_dashboard.py         # embeds fonts + data into dashboard/index.html
```

`dashboard/index.html` is then a single self-contained file — open it directly in a browser, or publish it
wherever a static HTML file can be hosted.

## The headline finding

Pooled across the 6 featured molecules, Saskatchewan and Alberta list new generics in an average of
~145 days; Quebec and Yukon take 6×+ longer. Sandoz-branded generics were the first entrant recorded in
59% of the province-listings where they appear. The same fast/slow split shows up on spot-checking outside
the featured 6 (e.g. olanzapine, quetiapine — the two molecules with the most generic competition in the
440-molecule dataset). Full numbers and caveats: [`docs/key_insights.md`](docs/key_insights.md).

## Why only 6 molecules get a sourced story, not all 440

Every molecule in `data/processed/` has real, observed access-speed data — the star schema doesn't
distinguish. What's genuinely hand-built is the **narrative layer**: a cited launch story per molecule
(patent litigation, press releases, Sandoz's own announcements) takes real research, and doing that for
440 molecules wasn't the point of a portfolio piece meant to demonstrate depth on a defensible story, not
an exhaustive production BI tool. The dashboard's search covers all 440 so the underlying pattern is
checkable beyond the 6 curated cases; `dim_molecule[is_featured]` marks which is which if you're exploring
the CSVs directly.

## Data sources

CIHI Pharmaceutical Data Tool (Formulary Coverage, Reimbursement Policies, Prescribed Drug Spending),
Statistics Canada Table 17-10-0005-01. All public, all downloaded programmatically — none of it requires a
license or an account. See [`docs/sources.md`](docs/sources.md) for exact URLs and what each file does and
doesn't contain.
