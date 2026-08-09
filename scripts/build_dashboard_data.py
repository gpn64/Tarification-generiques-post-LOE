"""Aggregate data/processed/*.csv into a compact JSON blob for the dashboard.

Writes dashboard/data.json (for inspection) and prints it minified so it can be
embedded directly into dashboard/index.html's <script id="dashboard-data"> tag.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROC_DIR = ROOT / "data" / "processed"
DASH_DIR = ROOT / "dashboard"

PROVINCE_ORDER = [
    "Newfoundland and Labrador", "Prince Edward Island", "Nova Scotia", "New Brunswick",
    "Quebec", "Ontario", "Manitoba", "Saskatchewan", "Alberta", "British Columbia", "Yukon",
]
PROVINCE_ABBR = {
    "Newfoundland and Labrador": "NL", "Prince Edward Island": "PE", "Nova Scotia": "NS",
    "New Brunswick": "NB", "Quebec": "QC", "Ontario": "ON", "Manitoba": "MB",
    "Saskatchewan": "SK", "Alberta": "AB", "British Columbia": "BC", "Yukon": "YT",
}
# Fixed order, matches the categorical color assignment hardcoded in the dashboard JS
# (MOLECULE_COLOR) -- keep these two in sync if the featured set ever changes.
FEATURED_MOLECULE_ORDER = [
    "Atorvastatin", "Rosuvastatin", "Lenalidomide", "Dimethyl fumarate", "Apixaban", "Sitagliptin",
]
# The staircase and timeline charts only ever render these 4 provinces / a 24-month
# window (see FOCUS_PROVINCES / CAP_MONTHS in dashboard/index_template.html) -- with
# 440 molecules now in scope, shipping unbounded data for all of them would bloat the
# embedded JSON for points the charts never draw. Keep these two in sync with the JS.
STAIRCASE_PROVINCES = ["Saskatchewan", "Alberta", "Ontario", "Quebec"]
TIMELINE_CAP_MONTHS = 24


def main():
    fact = pd.read_csv(PROC_DIR / "fact_formulary_access.csv", parse_dates=["din_market_date", "coverage_start_date"])
    dim_molecule = pd.read_csv(PROC_DIR / "dim_molecule.csv")
    dim_province = pd.read_csv(PROC_DIR / "dim_province.csv")
    dim_spending = pd.read_csv(PROC_DIR / "dim_spending_context.csv")

    generics = fact[fact["drug_type"] == "Generic"].copy()
    featured_set = set(dim_molecule[dim_molecule["is_featured"]]["molecule_group"])
    generics_featured = generics[generics["molecule_group"].isin(featured_set)]

    # --- province x molecule summary (avg days_to_coverage, generic count) ---
    summary = (
        generics.groupby(["molecule_group", "province"])
        .agg(
            avg_days_to_coverage=("days_to_coverage", "mean"),
            median_days_to_coverage=("days_to_coverage", "median"),
            n_generic_dins=("din", "nunique"),
            first_generic_coverage=("coverage_start_date", "min"),
        )
        .reset_index()
    )
    summary_records = []
    for _, r in summary.iterrows():
        summary_records.append({
            "molecule": r["molecule_group"],
            "province": r["province"],
            "avgDays": None if pd.isna(r["avg_days_to_coverage"]) else round(r["avg_days_to_coverage"], 1),
            "medianDays": None if pd.isna(r["median_days_to_coverage"]) else round(r["median_days_to_coverage"], 1),
            "nGenericDins": int(r["n_generic_dins"]),
        })

    # --- price staircase per molecule x province: rank -> pct ---
    # Restricted to the provinces the staircase chart actually draws (STAIRCASE_PROVINCES).
    staircase = (
        generics[generics["province"].isin(STAIRCASE_PROVINCES)]
        .groupby(["molecule_group", "province", "generic_entrant_rank_in_province"])
        .agg(pct=("modeled_price_pct_of_brand", "first"), date=("coverage_start_date", "min"))
        .reset_index()
    )
    staircase_records = {}
    for molecule, g1 in staircase.groupby("molecule_group"):
        staircase_records[molecule] = {}
        for province, g2 in g1.groupby("province"):
            g2 = g2.sort_values("generic_entrant_rank_in_province")
            staircase_records[molecule][province] = [
                {"rank": int(row["generic_entrant_rank_in_province"]),
                 "pct": float(row["pct"]),
                 "date": row["date"].strftime("%Y-%m-%d")}
                for _, row in g2.iterrows()
            ]

    # --- heatmap matrix: province x FEATURED molecule avg days_to_coverage ---
    # Restricted to the 6 featured molecules on purpose -- a 440-column heatmap isn't
    # readable. The full molecule list is still selectable via search elsewhere.
    heatmap = []
    for province in PROVINCE_ORDER:
        row = {"province": province, "values": {}}
        for molecule in FEATURED_MOLECULE_ORDER:
            match = summary[(summary["province"] == province) & (summary["molecule_group"] == molecule)]
            row["values"][molecule] = None if match.empty or pd.isna(match.iloc[0]["avg_days_to_coverage"]) else round(match.iloc[0]["avg_days_to_coverage"], 1)
        heatmap.append(row)

    # --- national cumulative generic entrant timeline per molecule (by DIN market date) ---
    # Capped to the window the timeline chart actually draws (TIMELINE_CAP_MONTHS).
    national = generics.drop_duplicates(subset=["molecule_group", "din"])[["molecule_group", "din", "din_market_date"]].dropna()
    timeline = {}
    for molecule, g in national.groupby("molecule_group"):
        g = g.sort_values("din_market_date")
        first_date = g["din_market_date"].min()
        points = []
        seen_dates = g["din_market_date"].drop_duplicates().sort_values()
        for d in seen_dates:
            months = round((d - first_date).days / 30.44, 1)
            if months > TIMELINE_CAP_MONTHS:
                break
            points.append({"monthsSinceFirst": months, "cumulativeDins": int((g["din_market_date"] <= d).sum())})
        timeline[molecule] = points

    # --- overall province ranking (6 featured molecules pooled -- keeps this figure
    # matching docs/key_insights.md and README.md, which were fact-checked against
    # exactly this set; the broader 440-molecule pool is exploratory, not re-verified) ---
    province_overall = (
        generics_featured.groupby("province")
        .agg(avgDays=("days_to_coverage", "mean"), n=("din", "count"))
        .reset_index()
        .sort_values("avgDays")
    )
    province_overall_records = [
        {"province": r["province"], "abbr": PROVINCE_ABBR[r["province"]],
         "avgDays": round(r["avgDays"], 1), "n": int(r["n"])}
        for _, r in province_overall.iterrows() if not pd.isna(r["avgDays"])
    ]

    # --- spending context (macro, not generic-specific) ---
    spending_records = []
    for _, r in dim_spending.dropna(subset=["public_spending_per_capita"]).iterrows():
        spending_records.append({
            "year": int(r["year"]), "province": r["province"],
            "perCapita": round(r["public_spending_per_capita"], 1),
        })

    national_din_counts = generics.groupby("molecule_group")["din"].nunique().to_dict()
    national_manufacturer_counts = {}
    for molecule, g in generics.groupby("molecule_group"):
        makers = g["brand_name"].str.extract(r"^(\S+)")[0].str.lower().nunique()
        national_manufacturer_counts[molecule] = int(makers)

    def none_if_nan(v):
        return None if pd.isna(v) else v

    molecule_meta = []
    for _, r in dim_molecule.iterrows():
        m = r["molecule_group"]
        molecule_meta.append({
            "molecule": m,
            "isFeatured": bool(r["is_featured"]),
            "brand": none_if_nan(r["brand_name_ref"]),
            "area": none_if_nan(r["therapeutic_area"]),
            "narrative": none_if_nan(r["loe_narrative"]),
            "sourceTitle": none_if_nan(r["loe_source_title"]),
            "sourceUrl": none_if_nan(r["loe_source_url"]),
            "nationalGenericDins": int(national_din_counts.get(m, 0)),
            "nationalManufacturers": national_manufacturer_counts.get(m, 0),
        })

    province_meta = []
    for _, r in dim_province.iterrows():
        province_meta.append({
            "province": r["province"], "abbr": PROVINCE_ABBR[r["province"]],
            "tierModel": r["tier_model"], "population": int(r["population"]),
        })

    # Sandoz insight also kept to the featured 6, matching docs/key_insights.md exactly.
    sandoz = generics_featured[generics_featured["brand_name"].str.contains("Sandoz", case=False, na=False)]
    sandoz_insight = {
        "avgRank": round(float(sandoz["generic_entrant_rank_in_province"].mean()), 2),
        "fieldAvgRank": round(float(generics_featured["generic_entrant_rank_in_province"].mean()), 2),
        "nMoleculesEntered": int(sandoz["molecule_group"].nunique()),
        "nTotalMolecules": int(generics_featured["molecule_group"].nunique()),
        "firstEntrantCount": int((sandoz["generic_entrant_rank_in_province"] == 1).sum()),
        "firstEntrantTotal": int(len(sandoz)),
    }

    data = {
        "sandozInsight": sandoz_insight,
        "provinceOrder": PROVINCE_ORDER,
        "provinceAbbr": PROVINCE_ABBR,
        "featuredMolecules": FEATURED_MOLECULE_ORDER,
        "allMolecules": sorted(dim_molecule["molecule_group"].unique().tolist()),
        "moleculeMeta": molecule_meta,
        "provinceMeta": province_meta,
        "summary": summary_records,
        "staircase": staircase_records,
        "heatmap": heatmap,
        "timeline": timeline,
        "provinceOverall": province_overall_records,
        "spending": spending_records,
    }

    DASH_DIR.mkdir(parents=True, exist_ok=True)
    dest = DASH_DIR / "data.json"
    dest.write_text(json.dumps(data, indent=2))
    print(f"Wrote {dest} ({dest.stat().st_size:,} bytes)")

    # Print a few headline numbers to ground the Key Insights copy.
    print("\n--- Headline numbers for Key Insights ---")
    print("Overall province ranking (avg days to coverage, all 6 molecules pooled):")
    for rec in province_overall_records:
        print(f"  {rec['province']:30s} {rec['avgDays']:7.1f} days  (n={rec['n']})")
    fastest = province_overall_records[0]
    slowest = province_overall_records[-1]
    print(f"\nFastest: {fastest['province']} ({fastest['avgDays']} d) | Slowest: {slowest['province']} ({slowest['avgDays']} d)")
    print(f"Gap: {round(slowest['avgDays'] - fastest['avgDays'],1)} days")


if __name__ == "__main__":
    main()
