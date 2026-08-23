# Post-LOE Generic Access & Pricing — Canada

How fast does a Canadian province actually list a new generic drug after patent expiry — and what does
that speed imply for price under each province's own pricing rules? Built as a portfolio project targeting
BI Excellence Commercial / generics work, using entirely public Canadian health data.

The interactive HTML dashboard remains a local-only working artifact. The Power BI project is versioned in
`PowerBI/` and includes the two report pages described below.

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

- **`data/raw/`** — the one-shot source snapshot: three CIHI Excel files, the StatCan archive, and its
  extracted population CSV.
- **`scripts/`** — the transformation pipeline. Builds the fact/dimension tables, applies the price model,
  and exports a clean star schema from the local source snapshot.
- **`data/reference/`** — the two curated inputs: which 6 molecules were tracked (with a sourced citation
  per molecule) and each province's generic-pricing-tier rule (transcribed from CIHI, with the source
  quote kept alongside).
- **`data/processed/`** — the star schema output (`fact_formulary_access.csv` + 3 dimension tables), ready
  to import into Power BI or anything else.
- **`PowerBI/`** — the versioned Power BI project, including the semantic model, report definition, and
  theme. Open `Post-LOE Generic Access and Pricing in Canada.pbip` in Power BI Desktop.
- **`screenshots/`** — screenshots of the two Power BI report pages for quick reference.
- **`docs/`** — data dictionary, key insights with the numbers behind them, and the full sources/methodology
  writeup. Power BI construction notes and DAX documentation are maintained locally and excluded from
  version control.

## Power BI report

The report is split into two focused pages so the analysis remains easy to scan.

### Executive Overview

The landing page presents the selected molecule, its LOE context, the main observed and modeled KPIs,
provincial access speed, and the all-molecule access-speed comparison. Key insights summarize the main
findings without requiring the reader to inspect every chart.

![Executive Overview](<screenshots/page1%20-%20executive%20overview.PNG>)

### Pricing and Timing Detail

The detail page focuses on the modeled price step-down by generic entrant, national generic competition
build-up over the first 24 months, and macro public drug spending per capita. It is intended for deeper
analysis after the overview page, with observed and modeled values clearly distinguished.

![Pricing and Timing Detail](<screenshots/page2%20-%20Pricing%20and%20Timing%20Detail.PNG>)

## The headline finding

Pooled across the six tracked molecules, Saskatchewan and Alberta list new generics in an average of
~150 days; Quebec and Manitoba take 3–6× longer. Sandoz-branded generics were the first entrant recorded
in 59% of the province-listings where they appear. Full numbers and caveats:
[`docs/key_insights.md`](docs/key_insights.md).

## Data sources

CIHI Pharmaceutical Data Tool (Formulary Coverage, Reimbursement Policies, Prescribed Drug Spending),
Statistics Canada Table 17-10-0005-01. The downloaded source snapshot is included in `data/raw/`; none of
the sources requires a license or an account. See [`docs/sources.md`](docs/sources.md) for exact URLs and
what each file does and doesn't contain.
