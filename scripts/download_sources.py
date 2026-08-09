"""Download raw source files into data/raw/.

Sources:
- CIHI Pharmaceutical Data Tool (Formulary Coverage, Reimbursement Policies,
  Prescribed Drug Spending) — public XLSX, no auth.
- StatCan Table 17-10-0005-01 (population estimates by province) — public
  WDS API, no auth.

Run: python scripts/download_sources.py
"""
import io
import json
import urllib.request
import zipfile
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def _get(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()

CIHI_FILES = {
    "formulary_coverage.xlsx": (
        "https://www.cihi.ca/sites/default/files/document/"
        "formulary-coverage-data-tool-data-table-en.xlsx"
    ),
    "reimbursement_policies.xlsx": (
        "https://www.cihi.ca/sites/default/files/document/"
        "reimbursement-policies-data-tables-en.xlsx"
    ),
    "prescribed_drug_spending.xlsx": (
        "https://www.cihi.ca/sites/default/files/document/"
        "prescribed-drug-spending-pharm-data-tool-data-tables-en.xlsx"
    ),
}

STATCAN_TABLE_ID = "17100005"
STATCAN_WDS_URL = (
    f"https://www150.statcan.gc.ca/t1/wds/rest/getFullTableDownloadCSV/"
    f"{STATCAN_TABLE_ID}/en"
)


def download_cihi_files():
    for filename, url in CIHI_FILES.items():
        dest = RAW_DIR / filename
        print(f"Downloading {filename} ...")
        content = _get(url)
        dest.write_bytes(content)
        print(f"  -> {dest} ({len(content):,} bytes)")


def download_statcan_population():
    print("Resolving StatCan population table download link ...")
    payload = json.loads(_get(STATCAN_WDS_URL, timeout=30))
    if payload.get("status") != "SUCCESS":
        raise RuntimeError(f"StatCan WDS API error: {payload}")
    zip_url = payload["object"]

    print(f"Downloading population zip from {zip_url} ...")
    zip_bytes = _get(zip_url)

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        csv_name = f"{STATCAN_TABLE_ID}.csv"
        dest = RAW_DIR / "statcan_population.csv"
        dest.write_bytes(zf.read(csv_name))
        print(f"  -> {dest}")


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    download_cihi_files()
    download_statcan_population()
    print("Done.")


if __name__ == "__main__":
    main()
