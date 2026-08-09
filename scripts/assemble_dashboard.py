"""Assemble dashboard/index.html from the template + embedded assets.

Substitutes font base64 blobs and the aggregated data.json into
dashboard/index_template.html, writing the final self-contained
dashboard/index.html (single file, no external requests -- required for
publishing as an Artifact).

Run after build_dashboard_data.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DASH_DIR = ROOT / "dashboard"
FONT_DIR = Path(
    "/tmp/claude-1000/-home-deck-Documents-Coding-Projects-Tarification-generiques-post-LOE-Tarification-generiques-post-LOE/"
    "78bd4620-01ae-468f-af00-173f92ef44d5/scratchpad/fonts"
)

FONT_FILES = {
    "__FONT_PUBLICSANS_LATIN_B64__": "publicsans-latin.b64",
    "__FONT_PUBLICSANS_LATINEXT_B64__": "publicsans-latinext.b64",
    "__FONT_PLEXMONO_400_B64__": "plexmono-400.b64",
    "__FONT_PLEXMONO_500_B64__": "plexmono-500.b64",
    "__FONT_PLEXMONO_600_B64__": "plexmono-600.b64",
}


def main():
    template = (DASH_DIR / "index_template.html").read_text()

    for placeholder, filename in FONT_FILES.items():
        b64 = (FONT_DIR / filename).read_text().strip()
        count = template.count(placeholder)
        if count == 0:
            raise ValueError(f"Placeholder {placeholder} not found in template")
        template = template.replace(placeholder, b64)

    data_json = (DASH_DIR / "data.json").read_text().strip()
    if "__DASHBOARD_DATA_JSON__" not in template:
        raise ValueError("Placeholder __DASHBOARD_DATA_JSON__ not found in template")
    template = template.replace("__DASHBOARD_DATA_JSON__", data_json)

    dest = DASH_DIR / "index.html"
    dest.write_text(template)
    print(f"Wrote {dest} ({dest.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
