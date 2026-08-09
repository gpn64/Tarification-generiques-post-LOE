"""Shortlist every molecule in Formulary Coverage with usable generic-competition data.

Unlike the 6 "featured" molecules in data/reference/molecule_loe_context.csv (each
manually researched and sourced), this shortlist is fully automatic: it groups
active-ingredient labels by stripping the salt-form parenthetical (the same rule
that works for the 6 featured molecules, e.g. "Sitagliptin (sitagliptin malate)"
-> "Sitagliptin"), keeps single-ingredient products only (combination products,
identified by a comma in the label, are excluded -- the naive split-on-"(" rule
would incorrectly merge e.g. "Amoxicillin" with "Amoxicillin, clavulanic acid"),
and requires at least 2 distinct generic DINs and presence in at least 8 of the
11 provinces.

This trades sourced narrative depth (only the 6 featured molecules have a citable
LOE story) for breadth: every molecule that clears the bar gets real, observed
days_to_coverage / generic_entrant_rank data in the dashboard, just without the
context card.

Run before build_fact_formulary_access.py.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
REF_DIR = ROOT / "data" / "reference"

MIN_GENERIC_DINS = 2
MIN_PROVINCES = 8


def molecule_group_from_label(label: str) -> str:
    return str(label).split(" (")[0].strip()


def main():
    print("Loading raw Formulary Coverage ...")
    df = pd.read_excel(RAW_DIR / "formulary_coverage.xlsx", sheet_name="Table 1", header=1)
    df = df[df["Jurisdiction"] != "End of worksheet"].copy()

    # Combination products (e.g. "Amoxicillin (...), clavulanic acid (...)") would be
    # mis-grouped by the naive split-on-"(" rule -- excluded, single ingredients only.
    single = df[~df["Active ingredients"].astype(str).str.contains(",", na=True)].copy()
    single["molecule_group"] = single["Active ingredients"].apply(molecule_group_from_label)

    generics = single[single["Drug type"] == "Generic"]
    agg = (
        generics.groupby("molecule_group")
        .agg(
            n_generic_dins=("DIN", "nunique"),
            n_provinces=("Jurisdiction", "nunique"),
            earliest_generic_date=("DIN market date", "min"),
        )
        .reset_index()
    )

    qualifying = agg[
        (agg["n_generic_dins"] >= MIN_GENERIC_DINS) & (agg["n_provinces"] >= MIN_PROVINCES)
    ].copy()

    featured = set(pd.read_csv(REF_DIR / "molecule_loe_context.csv")["molecule_group"])
    qualifying["is_featured"] = qualifying["molecule_group"].isin(featured)

    missing_featured = featured - set(qualifying["molecule_group"])
    if missing_featured:
        raise ValueError(f"Featured molecules not found in broad shortlist: {missing_featured}")

    qualifying = qualifying.sort_values(["is_featured", "n_generic_dins"], ascending=[False, False])
    dest = REF_DIR / "molecule_shortlist_broad.csv"
    qualifying.to_csv(dest, index=False)
    print(f"Wrote {len(qualifying):,} qualifying molecules -> {dest}")
    print(f"  of which {qualifying['is_featured'].sum()} are featured (sourced narrative)")


if __name__ == "__main__":
    main()
