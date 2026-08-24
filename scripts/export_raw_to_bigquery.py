"""Convert the raw CIHI/StatCan source tables into BigQuery-ready CSVs.

This does no transformation of the data itself (see build_fact_formulary_access.py /
build_price_model.py / export_star_schema.py for the actual analysis pipeline) --
it only makes the raw one-shot snapshots in data/raw/ (see docs/sources.md) loadable
by `bq load` / the BigQuery web console's schema autodetect:
  - picks the real "Table 1" header row and drops the CIHI cover-sheet/footnote rows
    that trail the data (identified generically as rows with fewer than 2 populated
    cells, since every real data row in these tables has several)
  - renames columns to BigQuery-safe snake_case identifiers (no spaces, no embedded
    newlines, no punctuation)
  - writes dates in ISO-8601 (YYYY-MM-DD) so autodetect infers a DATE column instead
    of STRING
  - writes UTF-8 CSV with no BOM and no index column

Output: data/bigquery/*.csv, one per source table.
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
REF_DIR = ROOT / "data" / "reference"
OUT_DIR = ROOT / "data" / "bigquery"


def clean_column_name(name: str) -> str:
    name = str(name).strip().lower().replace("\n", " ")
    name = re.sub(r"[^0-9a-z]+", "_", name)
    name = name.strip("_")
    if re.match(r"^\d", name):
        name = f"col_{name}"
    return name or "column"


def dedupe_columns(columns: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out = []
    for col in columns:
        if col not in seen:
            seen[col] = 0
            out.append(col)
        else:
            seen[col] += 1
            out.append(f"{col}_{seen[col]}")
    return out


def tidy_integer_like_floats(df: pd.DataFrame) -> pd.DataFrame:
    # Excel float64 columns that are only float because a footnote/blank row
    # introduced a NaN (e.g. DIN, beneficiary counts) should stay whole numbers
    # in the CSV -- "19" not "19.0" -- so BigQuery autodetect picks INTEGER.
    df = df.copy()
    for col in df.columns:
        if pd.api.types.is_float_dtype(df[col]):
            non_null = df[col].dropna()
            if len(non_null) and (non_null % 1 == 0).all():
                df[col] = df[col].astype("Int64")
    return df


def write_bq_csv(df: pd.DataFrame, dest: Path):
    df = tidy_integer_like_floats(df)
    df.columns = dedupe_columns([clean_column_name(c) for c in df.columns])
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.strftime("%Y-%m-%d")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(dest, index=False, encoding="utf-8")
    print(f"Wrote {len(df):,} rows x {len(df.columns)} cols -> {dest}")


def convert_cihi_table(filename: str, dest_name: str):
    df = pd.read_excel(RAW_DIR / filename, sheet_name="Table 1", header=1)
    # CIHI export template appends footnote/"End of worksheet" rows after the data,
    # each with a single populated cell -- every real data row here has several.
    df = df[df.notna().sum(axis=1) >= 2]
    write_bq_csv(df, OUT_DIR / dest_name)


def convert_population():
    df = pd.read_csv(RAW_DIR / "statcan_population.csv", low_memory=False, encoding="utf-8-sig")
    write_bq_csv(df, OUT_DIR / "statcan_population.csv")


def convert_reference_table(filename: str):
    # data/reference/*.csv are already clean, hand-curated snake_case tables --
    # this just applies the same integer-tidying/UTF-8 rules for consistency.
    df = pd.read_csv(REF_DIR / filename)
    write_bq_csv(df, OUT_DIR / filename)


def main():
    convert_cihi_table("formulary_coverage.xlsx", "formulary_coverage.csv")
    convert_cihi_table("reimbursement_policies.xlsx", "reimbursement_policies.csv")
    convert_cihi_table("prescribed_drug_spending.xlsx", "prescribed_drug_spending.csv")
    convert_population()
    convert_reference_table("molecule_loe_context.csv")
    convert_reference_table("province_generic_pricing_tiers.csv")


if __name__ == "__main__":
    main()
