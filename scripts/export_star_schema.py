"""Build the remaining dimension tables and finish the star schema in data/processed/.

Fact_Formulary_Access is already written by build_fact_formulary_access.py +
build_price_model.py. This script writes:
  - dim_molecule.csv       (data/reference/molecule_shortlist_broad.csv, left-joined
                             with the sourced narrative for the 6 is_featured molecules)
  - dim_province.csv       (StatCan population x province pricing tier policy)
  - dim_spending_context.csv (CIHI Prescribed Drug Spending, province x year, per capita)

Run after build_fact_formulary_access.py and build_price_model.py.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
REF_DIR = ROOT / "data" / "reference"
OUT_DIR = ROOT / "data" / "processed"


def build_dim_molecule():
    broad = pd.read_csv(REF_DIR / "molecule_shortlist_broad.csv")
    narrative = pd.read_csv(REF_DIR / "molecule_loe_context.csv").drop(
        columns=["active_ingredient_labels"]
    )
    df = broad.merge(narrative, on="molecule_group", how="left")
    dest = OUT_DIR / "dim_molecule.csv"
    df.to_csv(dest, index=False)
    print(f"Wrote {len(df):,} rows -> {dest} ({df['is_featured'].sum()} featured)")


def build_dim_province():
    tiers = pd.read_csv(REF_DIR / "province_generic_pricing_tiers.csv")

    pop = pd.read_csv(RAW_DIR / "statcan_population.csv", low_memory=False)
    pop = pop[(pop["Gender"] == "Total - gender") & (pop["Age group"] == "All ages")]
    pop = pop[pop["GEO"].isin(tiers["province"])]
    pop_latest_year = pop["REF_DATE"].max()
    pop_latest = pop[pop["REF_DATE"] == pop_latest_year][["GEO", "VALUE"]].rename(
        columns={"GEO": "province", "VALUE": "population"}
    )
    pop_latest["population_ref_year"] = pop_latest_year

    dim = tiers.merge(pop_latest, on="province", how="left")
    missing = dim[dim["population"].isna()]
    if len(missing):
        raise ValueError(f"Missing population for provinces: {missing['province'].tolist()}")

    dest = OUT_DIR / "dim_province.csv"
    dim.to_csv(dest, index=False)
    print(f"Wrote {len(dim)} rows -> {dest} (population reference year: {pop_latest_year})")


def build_dim_spending_context():
    df = pd.read_excel(RAW_DIR / "prescribed_drug_spending.xlsx", sheet_name="Table 1", header=1)
    df = df.dropna(subset=["Jurisdiction"])
    df = df.rename(
        columns={
            "Calendar year": "year",
            "Jurisdiction": "province",
            "Total public drug \nprogram spending \n($ millions)": "total_public_spending_millions",
            "Total number of \nactive beneficiaries": "total_beneficiaries",
        }
    )[["year", "province", "total_public_spending_millions", "total_beneficiaries"]]

    pop = pd.read_csv(RAW_DIR / "statcan_population.csv", low_memory=False)
    pop = pop[(pop["Gender"] == "Total - gender") & (pop["Age group"] == "All ages")]
    pop = pop[["REF_DATE", "GEO", "VALUE"]].rename(
        columns={"REF_DATE": "year", "GEO": "province", "VALUE": "population"}
    )

    merged = df.merge(pop, on=["year", "province"], how="left")
    merged["public_spending_per_capita"] = (
        merged["total_public_spending_millions"] * 1_000_000 / merged["population"]
    )

    dest = OUT_DIR / "dim_spending_context.csv"
    merged.to_csv(dest, index=False)
    print(f"Wrote {len(merged)} rows -> {dest}")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_dim_molecule()
    build_dim_province()
    build_dim_spending_context()


if __name__ == "__main__":
    main()
