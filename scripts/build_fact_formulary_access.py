"""Build the Fact_Formulary_Access table from the raw CIHI Formulary Coverage file.

Grain: DIN x Province (earliest coverage across all "Drug program" rows in that
province). Only the 6 molecules curated in data/reference/molecule_loe_context.csv
are kept.

Real, observed fields: din_market_date, coverage_start_date, days_to_coverage,
generic_entrant_rank_in_province.
Everything else derived here is a direct transformation of those real fields --
no modeling happens in this script (see build_price_model.py for the modeled
price overlay).
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
REF_DIR = ROOT / "data" / "reference"
OUT_DIR = ROOT / "data" / "processed"

ORAL_SOLID_TOKENS = ("tab", "cap", "capsule")
OTHER_FORM_TOKENS = ("inj", "sol", "patch", "syrup", "cream", "gel", "susp", "spray", "drop")


def dosage_form_group(brand_name: str) -> str:
    name = str(brand_name).lower()
    if any(tok in name for tok in OTHER_FORM_TOKENS):
        return "Other"
    if any(tok in name for tok in ORAL_SOLID_TOKENS):
        return "Oral solid"
    return "Oral solid"  # default: most retail generics in this dataset are oral solids


def load_molecule_map() -> pd.DataFrame:
    ctx = pd.read_csv(REF_DIR / "molecule_loe_context.csv")
    rows = []
    for _, row in ctx.iterrows():
        for label in [s.strip() for s in row["active_ingredient_labels"].split(";")]:
            rows.append({"active_ingredients": label, "molecule_group": row["molecule_group"]})
    return pd.DataFrame(rows)


def main():
    print("Loading raw Formulary Coverage (this file is large, ~550k rows) ...")
    df = pd.read_excel(RAW_DIR / "formulary_coverage.xlsx", sheet_name="Table 1", header=1)
    df = df[df["Jurisdiction"] != "End of worksheet"].copy()

    molecule_map = load_molecule_map()
    df = df.merge(molecule_map, left_on="Active ingredients", right_on="active_ingredients", how="inner")
    print(f"Rows after filtering to the 6 tracked molecules: {len(df):,}")

    # Grain: DIN x Jurisdiction -> earliest coverage across all "Drug program" rows.
    grouped = (
        df.groupby(
            [
                "molecule_group",
                "Active ingredients",
                "ATC5 code",
                "ATC5 description",
                "ATC4 code",
                "ATC4 description",
                "DIN",
                "Brand name",
                "Drug type",
                "DIN market date",
                "Jurisdiction",
            ],
            dropna=False,
        )["Coverage start date"]
        .min()
        .reset_index()
    )

    grouped = grouped.rename(
        columns={
            "Active ingredients": "active_ingredient",
            "ATC5 code": "atc5_code",
            "ATC5 description": "atc5_description",
            "ATC4 code": "atc4_code",
            "ATC4 description": "atc4_description",
            "DIN": "din",
            "Brand name": "brand_name",
            "Drug type": "drug_type",
            "DIN market date": "din_market_date",
            "Jurisdiction": "province",
            "Coverage start date": "coverage_start_date",
        }
    )

    grouped["dosage_form_group"] = grouped["brand_name"].apply(dosage_form_group)
    grouped["days_to_coverage"] = (
        grouped["coverage_start_date"] - grouped["din_market_date"]
    ).dt.days

    # ~2% of rows show coverage_start_date before din_market_date -- a real quirk in the
    # source data (e.g. re-listings/administrative date corrections), not a computation
    # error. Flagged rather than silently dropped or clipped; see docs/sources.md.
    grouped["data_quality_flag"] = ""
    grouped.loc[grouped["days_to_coverage"] < 0, "data_quality_flag"] = "negative_days_to_coverage"

    # generic_entrant_rank_in_province: dense rank of coverage_start_date among
    # Generic rows, within molecule_group x province. Brand rows get rank 0.
    grouped["generic_entrant_rank_in_province"] = 0
    is_generic = grouped["drug_type"] == "Generic"
    grouped.loc[is_generic, "generic_entrant_rank_in_province"] = (
        grouped[is_generic]
        .groupby(["molecule_group", "province"])["coverage_start_date"]
        .rank(method="dense")
        .astype(int)
    )

    out = grouped.sort_values(["molecule_group", "province", "drug_type", "coverage_start_date"])
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dest = OUT_DIR / "fact_formulary_access.csv"
    out.to_csv(dest, index=False)
    print(f"Wrote {len(out):,} rows -> {dest}")

    # Sanity check on rosuvastatine / Alberta, verified manually against the raw file earlier.
    check = out[(out["molecule_group"] == "Rosuvastatin") & (out["province"] == "Alberta")]
    print("\nRosuvastatin / Alberta cross-check:")
    print(check[["din", "brand_name", "drug_type", "din_market_date", "coverage_start_date",
                  "days_to_coverage", "generic_entrant_rank_in_province"]].to_string(index=False))


if __name__ == "__main__":
    main()
