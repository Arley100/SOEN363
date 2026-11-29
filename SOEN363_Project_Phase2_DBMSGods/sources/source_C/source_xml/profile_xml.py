"""
profile_xml.py - Task 1: initial profile of Source C (Africa, XML).

Writes out/profile.md with, for every table: record counts, field types,
missing values, duplicates and examples of formatting problems.
Malformed records are written to out/malformed_records.csv.

Run:  python profile_xml.py
"""

import re
from datetime import datetime

import pandas as pd

from xml_loader import OUT_DIR, id_column, load_source

MISSING = ["", "n/a", "-", "unknown"]

TYPES = [
    ("integer", r"-?\d+"),
    ("decimal", r"-?\d+\.\d+"),
    ("datetime", r"\d{4}/\d{2}/\d{2} \d{2}:\d{2}"),
    ("date", r"\d{4}/\d{2}/\d{2}"),
]

CATEGORY_FIELDS = [
    ("admissions", "category"), ("admissions", "status"), ("unit_stays", "unit"),
    ("triage", "sats"), ("diagnoses", "kind"), ("discharges", "destination"), ("patients", "sex"),
]

DATE_FIELDS = [
    ("patients", "birth_date"), ("admissions", "admit_dt"), ("triage", "assessed_dt"),
    ("unit_stays", "in_dt"), ("diagnoses", "dx_dt"), ("imaging", "performed_dt"),
    ("procedures", "proc_dt"), ("clinical_notes", "written_dt"),
]

VITAL_RANGES = {"pulse": (20, 250), "resp_rate": (4, 60), "spo2": (50, 100),
                "pain": (0, 10), "temp_c": (30, 45)}


def is_missing(value):
    return pd.isna(value) or str(value).strip().lower() in MISSING


def present(df, column):
    return [str(v).strip() for v in df[column] if not is_missing(v)]


def infer_type(values):
    # A type is chosen if at least 90% of the values look like it
    for name, pattern in TYPES:
        matches = sum(1 for v in values if re.fullmatch(pattern, v))
        if values and matches / len(values) >= 0.9:
            return f"{name} ({matches}/{len(values)})"
    return "text"


def main():
    tables, malformed = load_source()
    OUT_DIR.mkdir(exist_ok=True)
    malformed.to_csv(OUT_DIR / "malformed_records.csv", index=False)

    report = ["# Source C (Africa, XML) - Initial Profile\n"]

    # 1. Record counts
    counts = []
    for table, df in tables.items():
        bad = (malformed["table"] == table).sum()
        counts.append({"table": table, "loaded": len(df), "malformed": bad, "total": len(df) + bad})
    report.append("## Record counts\n")
    report.append(pd.DataFrame(counts).to_markdown(index=False) + "\n")
    report.append("Malformed records (missing or bad ID) are listed in malformed_records.csv.\n")

    # 2. Fields, types and missing values
    report.append("## Fields\n")
    report.append("Type shows how many non-missing values match it. "
                  f"Missing = absent or one of {MISSING}.\n")
    for table, df in tables.items():
        fields = []
        for column in df.columns:
            missing = sum(1 for v in df[column] if is_missing(v))
            fields.append({"field": column, "type": infer_type(present(df, column)), "missing": missing})
        report.append(f"### {table}\n")
        report.append(pd.DataFrame(fields).to_markdown(index=False) + "\n")

    # 3. Duplicates
    duplicates = []
    for table, df in tables.items():
        duplicates.append({"table": table,
                           "exact duplicates": df.astype(str).duplicated().sum(),
                           "repeated IDs": df[id_column(table)].duplicated().sum()})
    report.append("## Duplicates\n")
    report.append(pd.DataFrame(duplicates).to_markdown(index=False) + "\n")

    # 4. Formatting differences and invalid values
    report.append("## Formatting differences and invalid values\n")
    report.append("### Category labels\n")
    for table, column in CATEGORY_FIELDS:
        labels = tables[table][column].map(repr).value_counts()
        report.append(f"- {table}.{column}: " + ", ".join(f"{k} x{v}" for k, v in labels.items()))

    report.append("\n### Dates not in YYYY/MM/DD HH:MM\n")
    for table, column in DATE_FIELDS:
        fmt = "%Y/%m/%d" if column == "birth_date" else "%Y/%m/%d %H:%M"
        bad = []
        for value in present(tables[table], column):
            try:
                datetime.strptime(value, fmt)
            except ValueError:
                bad.append(value)
        report.append(f"- {table}.{column}: {len(bad)} bad, e.g. {bad[:3]}")

    report.append("\n### Triage values that are not numbers or out of range\n")
    for column, (low, high) in VITAL_RANGES.items():
        bad = []
        for value in present(tables["triage"], column):
            try:
                if not low <= float(value) <= high:
                    bad.append(value)
            except ValueError:
                bad.append(value)
        report.append(f"- {column} ({low}-{high}): {len(bad)} bad, e.g. {bad[:4]}")

    codes = present(tables["diagnoses"], "code")
    bad_codes = [c for c in codes if not re.fullmatch(r"(\d{3}|V\d{2}|E\d{3})(\.\d{1,2})?", c)]
    report.append("\n### ICD-9 codes not in the 000.00 / V00.00 / E000.0 format\n")
    report.append(f"- {len(bad_codes)} of {len(codes)}, e.g. {bad_codes[:6]}\n")

    (OUT_DIR / "profile.md").write_text("\n".join(report), encoding="utf-8")
    print(f"Profile written to {OUT_DIR / 'profile.md'}")


if __name__ == "__main__":
    main()
