# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-08-23

### Added

- BigQuery SQL pipeline (`sql/views/`): fact/dimension views built on top of the raw CIHI
  Formulary Coverage, Reimbursement Policies, and Prescribed Drug Spending tables, plus
  StatCan population data.
- Power BI report (two pages: Executive Overview, Pricing and Timing Detail) connected to
  the BigQuery views.
- Data dictionary, sources/methodology writeup, and key insights documentation (`docs/`).
