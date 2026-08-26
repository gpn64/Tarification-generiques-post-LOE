# Post-LOE Generic Access & Pricing — Canada

How fast does a Canadian province actually list a new generic drug after patent expiry — and what does
that speed imply for price under each province's own pricing rules? Built as a portfolio project targeting
BI Excellence Commercial / generics work, using entirely public Canadian health data.

The Power BI project is versioned in
`dashboard/powerbi/` and includes the two report pages described below.

## Why this exists, and why it isn't the project I started building

The original brief was a generic-price-erosion dashboard: track % of brand price by molecule and province,
quarterly, since 2020. I downloaded and inspected all four CIHI Pharmaceutical Data Tool files directly
before writing a line of pipeline code, and I couldn't find a price or spending figure below "province × year, all
drugs combined." That data isn't public.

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
- **`scripts/export_raw_to_bigquery.py`** — converts the raw snapshot and the two curated reference tables
  into BigQuery-ready CSVs (`data/bigquery/`), for upload as BigQuery tables.
- **`sql/views/`** — the transformation pipeline, as BigQuery views. Builds the fact/dimension tables and
  applies the price model directly on top of the uploaded raw tables — this is what Power BI queries. See
  [`sql/README.md`](sql/README.md) for setup.
- **`data/reference/`** — the two curated inputs: which 6 molecules were tracked (with a sourced citation
  per molecule) and each province's generic-pricing-tier rule (transcribed from CIHI, with the source
  quote kept alongside). Uploaded to BigQuery as small lookup tables via the script above.
- **`dashboard/powerbi/`** — the versioned Power BI project, including the semantic model, report definition,
  and theme. Open `Post-LOE Generic Access and Pricing in Canada.pbip` in Power BI Desktop. Connects to the
  BigQuery views in `sql/views/` via the BigQuery connector (Import mode).
- **`dashboard/assets/`** — source background and icon images used by the report's custom visuals (clean
  copies of the resources Power BI re-registers under `dashboard/powerbi/.../StaticResources/`).
- **`reports/screenshots/`** — screenshots of the two Power BI report pages for quick reference.
- **`docs/`** — data dictionary, key insights with the numbers behind them, and the full sources/methodology
  writeup. Power BI construction notes and DAX documentation are maintained locally and excluded from
  version control.

## Data warehousing: BigQuery as the transformation layer

The transformation pipeline for this project runs entirely as SQL inside BigQuery. Only the raw
CIHI/StatCan snapshot and two curated reference tables are converted to loadable CSV
(`scripts/export_raw_to_bigquery.py`) and uploaded as-is; every join, aggregation, and business rule from
that point on happens in the warehouse.

The four fact/dimension tables Power BI consumes ([`sql/views/`](sql/views/)) are `CREATE OR REPLACE VIEW` statements,
not one-off exports — each recomputes directly against the raw tables on every read, so refreshing the
source data never requires re-running a script or re-deriving anything by hand. The logic behind them is
plain standard SQL: `UNNEST` to unpack a semicolon-separated reference column into joinable rows,
`GROUP BY` + `MIN()` to collapse duplicate drug-program listings down to one row per DIN × province,
`DENSE_RANK() OVER (PARTITION BY ...)` to compute each generic's competitive entry order within its
province, and a `CASE` against a small pricing-tier reference table for the price model — all built as
readable CTEs rather than nested subqueries. See [`sql/README.md`](sql/README.md) for the table
dependencies and setup, and [`docs/data_dictionary.md`](docs/data_dictionary.md) for what each column means.

## Power BI report

The report is split into two focused pages so the analysis remains easy to scan.

### Executive Overview

The landing page presents the selected molecule, its LOE context, the main observed and modeled KPIs,
provincial access speed, and the all-molecule access-speed comparison. Key insights summarize the main
findings without requiring the reader to inspect every chart.

![Executive Overview](<reports/screenshots/page1%20-%20executive%20overview.PNG>)

### Pricing and Timing Detail

The detail page focuses on the modeled price step-down by generic entrant, national generic competition
build-up over the first 24 months, and macro public drug spending per capita. It is intended for deeper
analysis after the overview page, with observed and modeled values clearly distinguished.

![Pricing and Timing Detail](<reports/screenshots/page2%20-%20Pricing%20and%20Timing%20Detail.PNG>)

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

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE).
