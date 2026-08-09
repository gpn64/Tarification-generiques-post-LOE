"""Apply the modeled price overlay to Fact_Formulary_Access.

IMPORTANT: no dollar price for any molecule/DIN is available in any public CIHI
data tool (verified during planning). `modeled_price_pct_of_brand` is therefore
NOT an observed price -- it is a lookup driven entirely by two real inputs:
  1. generic_entrant_rank_in_province (real, computed in build_fact_formulary_access.py)
  2. dosage_form_group (real, derived from brand_name)
applied against the province's *documented* generic pricing tier percentages
(data/reference/province_generic_pricing_tiers.csv, sourced from CIHI
Reimbursement Policies). Brand rows (rank 0) are always 100%.

Run after build_fact_formulary_access.py.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REF_DIR = ROOT / "data" / "reference"
OUT_DIR = ROOT / "data" / "processed"


def tier_pct_for_rank(row, tiers_by_province) -> float:
    if row["drug_type"] != "Generic":
        return 100.0

    tier = tiers_by_province[row["province"]]
    rank = row["generic_entrant_rank_in_province"]
    is_oral_solid = row["dosage_form_group"] == "Oral solid"

    if rank <= 1:
        pct = tier["tier1_pct"]
    elif rank == 2:
        pct = tier["tier2_pct"]
    else:
        pct = tier["tier3_oral_solid_pct"] if is_oral_solid else tier["tier3_other_pct"]
    return float(pct)


def main():
    fact = pd.read_csv(OUT_DIR / "fact_formulary_access.csv")
    tiers = pd.read_csv(REF_DIR / "province_generic_pricing_tiers.csv")
    tiers_by_province = tiers.set_index("province").to_dict(orient="index")

    missing = set(fact["province"].unique()) - set(tiers_by_province.keys())
    if missing:
        raise ValueError(f"No pricing tier policy defined for provinces: {missing}")

    fact["modeled_price_pct_of_brand"] = fact.apply(
        lambda row: tier_pct_for_rank(row, tiers_by_province), axis=1
    )
    fact["price_value_type"] = fact["drug_type"].map(
        {"Brand": "Reference (100%)", "Generic": "Modeled (policy-tier based, not observed)"}
    )

    dest = OUT_DIR / "fact_formulary_access.csv"
    fact.to_csv(dest, index=False)
    print(f"Added modeled_price_pct_of_brand to {len(fact):,} rows -> {dest}")

    print("\nRosuvastatin / Alberta modeled price staircase (cross-check):")
    check = fact[(fact["molecule_group"] == "Rosuvastatin") & (fact["province"] == "Alberta")]
    print(
        check[["brand_name", "drug_type", "generic_entrant_rank_in_province",
               "dosage_form_group", "modeled_price_pct_of_brand"]]
        .drop_duplicates()
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
