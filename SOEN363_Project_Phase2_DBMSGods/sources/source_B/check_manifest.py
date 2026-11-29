from datetime import datetime as _dt
from pathlib import Path as _P
from loader import load_file as _load, is_missing as _miss, is_datetime as _is_dt
import re as _re
import csv
import json
from collections import Counter
from pathlib import Path

MANIFEST = Path("raw/manifest.csv")
PROFILE = Path("out/profile.json")

# --------------------------------------------------------------------------
# 1. Load manifest counts grouped by (file, problem_type)
# --------------------------------------------------------------------------
with open(MANIFEST, encoding="utf-8") as f:
    manifest_rows = list(csv.DictReader(f))

manifest = Counter((r["file"], r["problem_type"]) for r in manifest_rows)

# --------------------------------------------------------------------------
# 2. Load profile
# --------------------------------------------------------------------------
with open(PROFILE, encoding="utf-8") as f:
    profile = json.load(f)

# --------------------------------------------------------------------------
# 3. Build our detected counts, mapping to manifest problem_type labels
# --------------------------------------------------------------------------
detected = Counter()

# --- missing values ---
for tbl, filename in [
    ("admissions", "admissions.csv"),
    ("diagnoses",  "diagnoses.csv"),
    ("discharges", "discharges.csv"),
    ("patients",   "patients.csv"),
    ("staff",      "staff.csv"),
    ("triage",     "triage.csv"),
    ("unit_stays", "unit_stays.csv"),
]:
    missing = profile[tbl].get("missing", {})
    # Required vs optional distinction per file (from manifest labels)
    # patients: phone is optional, birth_date/sex are required
    # triage: current_meds is optional, priority is required
    # unit_stays: move_reason is optional, out_ts is required
    # discharges: discharge_meds/instructions/appointments are optional, destination is required
    OPTIONAL = {
        "patients":   {"phone"},
        "triage":     {"current_meds"},
        "unit_stays": {"move_reason"},
        "discharges": {"discharge_meds", "instructions", "appointments"},
    }
    optional_cols = OPTIONAL.get(tbl, set())
    for col, count in missing.items():
        label = "missing optional value" if col in optional_cols else "missing required value"
        detected[(filename, label)] += count

# --- exact duplicates ---
for tbl, filename in [
    ("admissions", "admissions.csv"),
    ("patients",   "patients.csv"),
]:
    extra = profile[tbl]["duplicates"]["exact_extra"]
    if extra:
        detected[(filename, "exact duplicate")] += extra

CANONICAL = {
    "admissions.adm_category": {"ER", "Urgent Care", "Planned", "Day Case"},
    "unit_stays.unit":         {"Ward", "Emergency Dept", "ICU", "CCU", "MICU", "SICU"},
    "patients.sex":            {"M", "F"},
    "patients.life_flag":      {"ALIVE", "DECEASED"},
}
cat = profile["examples"]["categorical"]
for key, canonical_set in CANONICAL.items():
    tbl, col = key.split(".")
    filename = tbl.replace("unit_stays", "unit_stays") + ".csv"
    # filename mapping
    fname_map = {
        "admissions": "admissions.csv",
        "unit_stays": "unit_stays.csv",
        "patients":   "patients.csv",
        "triage":     "triage.csv",
    }
    fname = fname_map[tbl]
    for val, count in cat[key].items():
        if val not in canonical_set:
            # exclude missing markers
            if val.strip().lower() not in {"", "n/a", "none"}:
                detected[(fname, "inconsistent text")] += count

adm_rows, _ = _load(_P("raw/admissions.csv"))
adm_ts_present = [r["adm_ts"] for r in adm_rows if not _miss(r["adm_ts"])]
adm_tz = [v for v in adm_ts_present if v.endswith("Z") or v.endswith("UTC")]
adm_other = [v for v in adm_ts_present if not _is_dt(v) and v not in adm_tz]
detected[("admissions.csv", "unknown time zone")] += len(adm_tz)
detected[("admissions.csv", "invalid or ambiguous date")] += len(adm_other)

# patients birth_date: invalid dates
date_p = profile["examples"]["date_problems"]
detected[("patients.csv", "invalid date")
         ] += date_p["patients.birth_date"]["failure_count"]

# --- ICD-9 formatting ---
detected[("diagnoses.csv", "formatting problem")
         ] += profile["examples"]["icd9"]["wrong_format_count"]

# --- patients inconsistent text: name columns with leading/trailing/double spaces ---
pat_rows, _ = _load(_P("raw/patients.csv"))
name_ws = sum(
    1 for r in pat_rows
    for col in ("given_name", "family_name")
    if r[col] != r[col].strip() or "  " in r[col]
)
detected[("patients.csv", "inconsistent text")] += name_ws

# --- out-of-range numbers ---
oor = profile["examples"]["out_of_range"]
total_invalid = sum(v["count"] for v in oor.values())
detected[("triage.csv", "invalid number")] += total_invalid

# Gather all (file, problem_type) keys from both sides
all_keys = sorted(set(manifest.keys()) | set(detected.keys()))

print(f"{'file':<22} {'problem_type':<35} {'manifest':>8} {'detected':>8} {'gap':>6}  note")
print("-" * 100)

CAN_DETECT = {
    "missing required value",
    "missing optional value",
    "exact duplicate",
    "inconsistent text",
    "invalid date",
    "invalid or ambiguous date",
    "unknown time zone",
    "formatting problem",
    "invalid number",
}

for file, ptype in all_keys:
    m = manifest.get((file, ptype), 0)
    d = detected.get((file, ptype), 0)
    gap = d - m
    detectable = "YES" if ptype in CAN_DETECT else "not yet"
    gap_str = f"{gap:+d}" if gap != 0 else "  0"
    print(f"{file:<22} {ptype:<35} {m:>8} {d:>8} {gap_str:>6}  {detectable}")

print()
print("Gap > 0 means we over-count. Gap < 0 means we under-detect.")
print("'not yet' rows need cross-table or entity-matching checks (cleaner's to-do).")
