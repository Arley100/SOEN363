# Step 1

import csv
import json
import re
from collections import Counter
from pathlib import Path
from datetime import datetime

DATA_DIR = Path("raw")

TABLE_KEYS = {
    "admissions": "adm_no",
    "diagnoses":  "dx_no",
    "discharges": "dis_no",
    "patients":   "pat_no",
    "staff":      "staff_code",
    "triage":     "triage_no",
    "unit_stays": "stay_no",
}

FILES = {
    "admissions": "admissions.csv",
    "diagnoses":  "diagnoses.csv",
    "discharges": "discharges.csv",
    # "manifest": "manifest.csv",
    "patients":   "patients.csv",
    "staff":      "staff.csv",
    "triage":     "triage.csv",
    "unit_stays": "unit_stays.csv",
}


def load_file(path):
    """Read a CSV once; return (good_rows, bad_rows).

    good_rows - list of dicts built with zip(header, row)
    bad_rows  - list of (file_name, line_no, raw_text, reason)
    """
    path = Path(path)
    good, bad = [], []
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        for line_no, row in enumerate(reader, start=2):
            if len(row) == len(header):
                good.append(dict(zip(header, row)))
            else:
                bad.append(
                    (path.name, line_no, "|".join(row), "wrong field count"))
    return good, bad


MISSING_MARKERS = {"", "n/a"}


def is_missing(value):
    return value.strip().lower() in MISSING_MARKERS


def is_int(s):
    try:
        int(s)
        return True
    except ValueError:
        return False


def is_decimal(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


def is_date(s):
    try:
        datetime.strptime(s, "%d/%m/%Y")
        return True
    except ValueError:
        return False


def is_datetime(s):
    try:
        datetime.strptime(s, "%d/%m/%Y %H:%M")
        return True
    except ValueError:
        return False


def infer_type(values):
    """Return (type_name, pct) for the best-fitting type across non-missing values."""
    if not values:
        return "text", 0.0
    n = len(values)
    for label, fn in [("datetime", is_datetime), ("date", is_date),
                      ("int", is_int), ("decimal", is_decimal)]:
        pct = sum(fn(v) for v in values) / n * 100
        if pct > 0:
            return label, pct
    return "text", 0.0


def profile_examples(tables):
    """Print and return a dict of problem examples for the four checks."""
    examples = {}

    # ------------------------------------------------------------------
    # 1. CATEGORICAL COLUMNS — distinct raw values with counts
    # ------------------------------------------------------------------
    CATEGORICAL = [
        ("admissions", "adm_category"),
        ("admissions", "adm_state"),
        ("unit_stays", "unit"),
        ("triage",     "priority"),
        ("diagnoses",  "dx_kind"),
        ("discharges", "destination"),
        ("patients",   "sex"),
        ("patients",   "life_flag"),
    ]
    print("=== 1. CATEGORICAL VALUES ===")
    cat_data = {}
    for tbl, col in CATEGORICAL:
        counts = Counter(r[col] for r in tables[tbl])
        cat_data[f"{tbl}.{col}"] = dict(counts.most_common())
        print(f"\n{tbl}.{col}:")
        for val, n in counts.most_common():
            print(f"  {repr(val):20} {n}")
    examples["categorical"] = cat_data

    # ------------------------------------------------------------------
    # 2. DATES — failing values and trailing-Z anomalies
    # ------------------------------------------------------------------
    DATE_COLS = [
        ("patients",   "birth_date", is_date),
        ("admissions", "adm_ts",     is_datetime),
        ("triage",     "triage_ts",  is_datetime),
        ("discharges", "dis_ts",     is_datetime),
        ("unit_stays", "in_ts",      is_datetime),
        ("unit_stays", "out_ts",     is_datetime),
        ("diagnoses",  "dx_ts",      is_datetime),
    ]
    print("\n=== 2. DATE / DATETIME PROBLEMS ===")
    date_data = {}
    for tbl, col, check_fn in DATE_COLS:
        present = [r[col] for r in tables[tbl] if not is_missing(r[col])]
        failures = [v for v in present if not check_fn(v)]
        z_values = [v for v in present if v.endswith("Z")]
        date_data[f"{tbl}.{col}"] = {
            "failure_count": len(failures),
            "failure_examples": failures[:3],
            "trailing_z_count": len(z_values),
            "trailing_z_examples": z_values[:3],
        }
        if failures:
            print(f"\n{tbl}.{col} — format failures ({len(failures)} total):")
            for v in failures[:3]:
                print(f"  {repr(v)}")
        if z_values:
            print(f"{tbl}.{col} — trailing Z ({len(z_values)} total):")
            for v in z_values[:3]:
                print(f"  {repr(v)}")
    examples["date_problems"] = date_data

    # ------------------------------------------------------------------
    # 3. ICD-9 CODES — format check
    #    Numeric:  3 digits, optional dot + 1-2 digits  e.g. 410, 410.1
    #    V-codes:  V + 2 digits, optional dot + 1-2     e.g. V72, V72.3
    #    E-codes:  E + 3 digits, optional dot + 1-2     e.g. E812, E812.0
    # ------------------------------------------------------------------
    ICD9_PATTERN = re.compile(r"(\d{3}|V\d{2}|E\d{3})(\.\d{1,2})?$")
    print("\n=== 3. ICD-9 FORMAT PROBLEMS ===")
    icd9_values = [r["icd9"]
                   for r in tables["diagnoses"] if not is_missing(r["icd9"])]
    bad_icd9 = [v for v in icd9_values if not ICD9_PATTERN.fullmatch(v)]
    print(
        f"diagnoses.icd9 — wrong format: {len(bad_icd9)} of {len(icd9_values)}")
    for v in bad_icd9[:5]:
        print(f"  {repr(v)}")
    examples["icd9"] = {
        "total": len(icd9_values),
        "wrong_format_count": len(bad_icd9),
        "wrong_format_examples": bad_icd9[:5],
    }

    # ------------------------------------------------------------------
    # 4. NUMERIC RANGES — out-of-range values with worst examples
    #    pulse:     20–250  (clinical floor/ceiling for a recorded ER visit)
    #    spo2:      50–100  (can't exceed 100%; below 50 is non-survivable)
    #    pain_0_10: 0–10    (scale is defined as 0–10, nothing outside is valid)
    #    temp_f:    90–108  (hypothermia floor ~90°F; hyperpyrexia ceiling ~108°F)
    #    resp_rate: 4–60    (bradypnoea floor ~4; tachypnoea ceiling ~60)
    # ------------------------------------------------------------------
    RANGES = [
        ("pulse",     int,    20,  250),
        ("spo2",      int,    50,  100),
        ("pain_0_10", int,     0,   10),
        ("temp_f",    float,  90,  108),
        ("resp_rate", int,     4,   60),
    ]
    print("\n=== 4. OUT-OF-RANGE NUMBERS ===")
    range_data = {}
    for col, cast, lo, hi in RANGES:
        values = [r[col] for r in tables["triage"] if not is_missing(r[col])]
        out = []
        for v in values:
            try:
                n = cast(v)
                if n < lo or n > hi:
                    out.append(n)
            except ValueError:
                pass
        out.sort(key=lambda x: abs(x - (lo + hi) / 2), reverse=True)
        range_data[col] = {"range": [lo, hi],
                           "count": len(out), "worst": out[:5]}
        print(f"\ntriage.{col} [{lo}-{hi}] — {len(out)} out-of-range:")
        for v in out[:5]:
            print(f"  {v}")
    examples["out_of_range"] = range_data

    return examples


def main():
    profile = {}
    tables = {}
    all_problems = []

    for name, filename in FILES.items():
        good, bad = load_file(DATA_DIR / filename)
        tables[name] = good
        all_problems.extend(bad)
        profile[name] = {"rows": len(good), "malformed": len(bad)}
        print(f"{name}: {len(good)}")

    out_dir = Path("out")
    out_dir.mkdir(exist_ok=True)
    with open(out_dir / "malformed_rows.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["file", "line_no", "raw_text", "reason"])
        writer.writerows(all_problems)
    print(f"malformed rows: {len(all_problems)}")

    # missing counts
    print()
    for name, rows in tables.items():
        if not rows:
            continue
        missing = {}
        for col in rows[0].keys():
            count = sum(1 for row in rows if is_missing(row[col]))
            if count > 0:
                missing[col] = count
                print(f"{name}.{col}: {count}")
        profile[name]["missing"] = missing

    # duplicate counts
    print()
    for name, rows in tables.items():
        if not rows:
            continue
        exact_counts = Counter(tuple(r.values()) for r in rows)
        exact_extra = sum(c - 1 for c in exact_counts.values() if c > 1)
        key_col = TABLE_KEYS.get(name)
        key_counts = Counter(r[key_col] for r in rows)
        key_extra = sum(c - 1 for c in key_counts.values() if c > 1)
        profile[name]["duplicates"] = {
            "exact_extra": exact_extra, "key_extra": key_extra}
        print(f"{name}: exact_extra={exact_extra}, key_extra={key_extra}")

    # inferred types
    print()
    for name, rows in tables.items():
        if not rows:
            continue
        types = {}
        for col in rows[0].keys():
            present = [r[col] for r in rows if not is_missing(r[col])]
            type_name, pct = infer_type(present)
            types[col] = {"type": type_name, "pct": round(pct, 1)}
            print(f"{name}.{col}: {type_name} ({pct:.1f}%)")
        profile[name]["types"] = types

    # examples
    print()
    profile["examples"] = profile_examples(tables)

    with open(out_dir / "profile.json", "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2)
    print("\nprofile written to out/profile.json")


if __name__ == "__main__":
    main()
