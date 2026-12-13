import csv
import sys

# Hard-coded expected primary language for known publishers
EXPECTED_LANGUAGE = {
    "Zee News": "Hindi",
    "bhaskar.com": "Hindi",
    "Dainik Bhaskar": "Hindi",
    "NDTV": "English, Hindi",
    "ndtv.com": "English",
    "ndtv.in": "English",
}

# Known direct/PMP-only publishers (should not be presented as open programmatic)
DIRECT_ONLY = {"Netflix", "JioHotstar"}  # CTV rows specifically

def check_duplicates(rows):
    """Flag rows that share a parent brand (simple heuristic)."""
    issues = []
    brands = {}
    for row in rows:
        name = row.get("site_or_app", "").lower()
        # Simple grouping: treat domain stem and app name as same brand
        if "ndtv" in name:
            brand = "NDTV"
        elif "bhaskar" in name:
            brand = "Dainik Bhaskar"
        elif "way2news" in name:
            brand = "Way2News"
        elif "jiohotstar" in name:
            brand = "JioHotstar"
        elif "netflix" in name:
            brand = "Netflix"
        else:
            brand = name
        brands.setdefault(brand, []).append(row.get("row"))
    for brand, rows_list in brands.items():
        if len(rows_list) > 1:
            issues.append({
                "row": ",".join(rows_list),
                "issue_type": "Duplicate parent brand",
                "severity": "High",
                "message": f"Rows {rows_list} belong to {brand}; summing them will double-count audience."
            })
    return issues

def check_language(rows):
    """Flag language anomalies against expected primary language."""
    issues = []
    for row in rows:
        name = row.get("site_or_app", "")
        lang = row.get("language", "")
        if name in EXPECTED_LANGUAGE:
            expected = EXPECTED_LANGUAGE[name]
            # If the row language does not contain the expected primary language, flag it
            if expected.lower() not in lang.lower():
                issues.append({
                    "row": row.get("row"),
                    "issue_type": "Language anomaly",
                    "severity": "High",
                    "message": f"{name} expected primary language '{expected}' but row says '{lang}'."
                })
    return issues

def check_audience_split(rows, audience_data):
    """Flag missing audience splits and check income sum."""
    issues = []
    for row in rows:
        row_id = row.get("row")
        if row_id not in audience_data:
            issues.append({
                "row": row_id,
                "issue_type": "Missing audience split",
                "severity": "High",
                "message": "No gender/age/income split available; demographic filtering is unreliable."
            })
        else:
            income = audience_data[row_id].get("income", [])
            total = sum(income)
            if total != 100:
                issues.append({
                    "row": row_id,
                    "issue_type": "Income split sum error",
                    "severity": "Medium",
                    "message": f"Income split sums to {total}%, not 100%."
                })
    return issues

def check_programmatic(rows):
    """Flag direct-only publishers if marked as open programmatic."""
    issues = []
    for row in rows:
        name = row.get("site_or_app", "")
        platform = row.get("platform", "")
        if name in DIRECT_ONLY and platform == "CTV":
            issues.append({
                "row": row.get("row"),
                "issue_type": "Programmatic status mismatch",
                "severity": "High",
                "message": f"{name} CTV is direct/PMP, not open programmatic. Row should be flagged as PMP/Direct."
            })
    return issues

def main(input_csv, output_csv):
    with open(input_csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    # Example audience data: only tv9hindi.com has a split in the sample
    audience_data = {
        "tv9hindi.com": {"income": [4, 12, 27, 33, 25]}  # sums to 101
    }

    all_issues = []
    all_issues.extend(check_duplicates(rows))
    all_issues.extend(check_language(rows))
    all_issues.extend(check_audience_split(rows, audience_data))
    all_issues.extend(check_programmatic(rows))

    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["row", "issue_type", "severity", "message"])
        writer.writeheader()
        writer.writerows(all_issues)

    print(f"Wrote {len(all_issues)} issues to {output_csv}")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python data_quality.py <input.csv> <output.csv>")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])