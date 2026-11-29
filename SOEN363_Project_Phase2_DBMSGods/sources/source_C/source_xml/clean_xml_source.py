"""
clean_xml_source.py - Task 2: clean and standardise Source C (Africa, XML).

Uses xml_loader.py to read the raw files (they are never modified), then:
  1. removes exact duplicate records
  2. trims whitespace and turns placeholders ("", N/A, -, Unknown) into nulls
  3. maps source labels to the Phase 1 values (e.g. Casualty -> Emergency, Red -> Emergency)
  4. converts dates to ISO "YYYY-MM-DD HH:MM" in local time (SAST, UTC+2)
  5. fixes units and flags impossible triage numbers
  6. fixes ICD-9 code formatting and checks codes against the official CMS list
  7. rejects records missing required values or pointing at staff that does not exist
  8. merges patients registered twice (same name, birth date and sex)
  9. checks references between records and the order of hospital events
 10. rejects children of rejected records

Decisions:
  - Corrected: formatting only, when the true value is certain.
  - Set to null (record kept): optional values that are missing or invalid.
  - Rejected (quarantine.csv): required values missing or invalid, broken references,
    events in an impossible order. We never invent a value to make a record pass.

Outputs in out/clean/:
  one CSV per table, quarantine.csv, cleaning_log.csv, patient_merge_map.csv,
  patient_review.csv, icd9_dictionary.csv, cleaning_summary.md

Run:  python clean_xml_source.py
"""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from xml_loader import FIELDS, OUT_DIR, id_column, load_source

SOURCE_SYSTEM = "GautengProvincialHIS"
CONTINENT = "Africa"
CLEAN_DIR = OUT_DIR / "clean"
CMS_DIR = Path(__file__).parent.parent / "reference" / "icd9_cms_v32"

PLACEHOLDERS = ["", "n/a", "-", "unknown"]

# ---------------------------------------------------------------------------
# Source label (lower case) -> Phase 1 value
# ---------------------------------------------------------------------------
ADMISSION_TYPE = {"casualty": "Emergency", "emergency": "Emergency", "urgent": "Urgent",
                  "booked": "Elective", "elective": "Elective", "day clinic": "Outpatient",
                  "neonatal": "Newborn"}
ADMISSION_STATUS = {"admitted": "Active", "in ward": "Active",
                    "discharged": "Completed", "deceased": "Completed"}
UNIT_TYPE = {"casualty": "ED", "trauma unit": "ED", "icu": "ICU", "cardiac icu": "CCU",
             "ccu": "CCU", "medical ward": "General Ward", "surgical ward": "General Ward",
             "neonatal ward": "General Ward"}
TRIAGE_PRIORITY = {"red": "Emergency", "orange": "High", "yellow": "Medium", "green": "Low"}
DIAGNOSIS_TYPE = {"principal": "Primary", "primary": "Primary",
                  "additional": "Secondary", "secondary": "Secondary"}
DESTINATION = {"home": "Home", "rehab facility": "Rehabilitation", "transfer out": "Transfer",
               "deceased": "Expired", "rip": "Expired"}
SEX = {"m": "Male", "male": "Male", "f": "Female", "female": "Female"}
LIFE_STATUS = {"living": "Alive", "deceased": "Deceased"}
NOTE_TYPE = {"discharge summary": "Discharge Summary", "casualty assessment": "Emergency Assessment",
             "ward round": "Progress Note", "progress": "Progress Note"}
REQUEST_PRIORITY = {"routine": "Routine", "urgent": "Urgent", "stat": "Urgent"}
MODALITIES = ["Chest X-Ray", "Portable Chest X-Ray", "CT Chest", "Echocardiogram",
              "CT Coronary Angiography", "CT Head", "MRI Brain", "X-Ray Femur", "X-Ray Pelvis",
              "X-Ray Knee", "Abdominal Ultrasound", "CT Abdomen", "Renal Ultrasound",
              "MRI Lumbar Spine", "X-Ray Lumbar Spine"]
MODALITY = {m.lower(): m for m in MODALITIES}

CATEGORY_FIELDS = {
    "patients": {"sex": SEX, "vital_status": LIFE_STATUS},
    "admissions": {"category": ADMISSION_TYPE, "status": ADMISSION_STATUS},
    "triage": {"sats": TRIAGE_PRIORITY},
    "unit_stays": {"unit": UNIT_TYPE},
    "diagnoses": {"kind": DIAGNOSIS_TYPE},
    "diagnostic_requests": {"priority": REQUEST_PRIORITY},
    "imaging": {"modality": MODALITY},
    "discharges": {"destination": DESTINATION},
    "clinical_notes": {"note_type": NOTE_TYPE},
}

DATE_FIELDS = {
    "patients": ["birth_date"], "admissions": ["admit_dt"], "triage": ["assessed_dt"],
    "unit_stays": ["in_dt", "out_dt"], "diagnoses": ["dx_dt"],
    "diagnostic_requests": ["requested_dt"], "imaging": ["performed_dt"],
    "procedures": ["proc_dt"], "discharges": ["discharge_dt"], "clinical_notes": ["written_dt"],
}

# Based on the NOT NULL columns of the Phase 1 schema
REQUIRED = {
    "staff": ["given", "surname"],
    "patients": ["given", "surname", "birth_date", "sex", "vital_status"],
    "admissions": ["admit_dt", "category", "status"],
    "triage": ["nurse", "assessed_dt", "sats"],
    "unit_stays": ["doctor", "unit", "in_dt"],
    "diagnoses": ["doctor", "code", "kind", "dx_dt"],
    "diagnostic_requests": ["doctor", "requested_dt"],
    "imaging": ["radiographer", "modality", "performed_dt"],
    "procedures": ["proc_name", "proc_dt"],
    "discharges": ["doctor", "discharge_dt", "destination"],
    "clinical_notes": ["author", "note_type", "written_dt"],
}

STAFF_FIELDS = {
    "triage": ["nurse"], "unit_stays": ["doctor"], "diagnoses": ["doctor"],
    "diagnostic_requests": ["doctor"], "imaging": ["radiographer"], "procedures": ["surgeon"],
    "discharges": ["doctor"], "clinical_notes": ["author"],
}

VITAL_RANGES = {"pulse": (20, 250), "resp_rate": (4, 60), "spo2": (50, 100), "pain": (0, 10)}

ID_COLUMNS = ["staff_no", "patient_no", "admission_no", "triage_no", "stay_no", "dx_no",
              "request_no", "imaging_no", "proc_no", "discharge_no", "note_no",
              "nurse", "doctor", "radiographer", "surgeon", "author"]

change_log = []
quarantine = []


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def set_value(table, row, field, new_value, rule):
    """Change a value and write the change to the cleaning log."""
    old_value = row[field]
    if new_value == old_value:
        return
    change_log.append({"table": table, "record_id": row[id_column(table)], "field": field,
                       "old_value": old_value, "new_value": new_value, "rule": rule})
    row[field] = new_value
    if new_value is None:
        row["_why"][field] = rule


def reject(table, row, rule, reason):
    quarantine.append({"table": table, "record_id": row[id_column(table)], "rule": rule,
                       "reason": reason, "raw": json.dumps(row["_raw"], ensure_ascii=False)})


def keep_rows(rows, table, find_problem):
    """find_problem(row) returns None to keep the row, or (rule, reason) to reject it."""
    kept = []
    for row in rows[table]:
        problem = find_problem(row)
        if problem is None:
            kept.append(row)
        else:
            reject(table, row, problem[0], problem[1])
    rows[table] = kept


def to_datetime(text):
    if len(text) == 10:
        return datetime.strptime(text, "%Y-%m-%d")
    return datetime.strptime(text, "%Y-%m-%d %H:%M")


def try_parse(text, fmt):
    try:
        return datetime.strptime(text, fmt)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Field cleaning
# ---------------------------------------------------------------------------

def remove_exact_duplicates(rows, table):
    seen_records = set()
    seen_ids = set()

    def find_problem(row):
        record = tuple(row["_raw"].values())
        record_id = row[id_column(table)]
        if record in seen_records:
            return "exact_duplicate", "identical to an earlier record"
        if record_id in seen_ids:
            return "duplicate_id", f"ID {record_id} already used by a different record"
        seen_records.add(record)
        seen_ids.add(record_id)
        return None

    keep_rows(rows, table, find_problem)


def clean_text(rows, table):
    for row in rows[table]:
        for field in FIELDS[table]:
            value = row[field]
            if value is None:
                continue
            new_value = " ".join(value.split())
            if new_value.lower() in PLACEHOLDERS:
                set_value(table, row, field, None, "placeholder_to_null")
            else:
                set_value(table, row, field, new_value, "whitespace")


def fix_name_case(rows):
    # Only obvious cases (THABO, thabo, tHABO) so names like "van der Merwe" stay as they are
    for row in rows["patients"]:
        for field in ["given", "surname"]:
            name = row[field]
            if name is None:
                continue
            if name.isupper() or name.islower() or (name[0].islower() and name[1:].isupper()):
                set_value("patients", row, field, name.title(), "name_capitalisation")


def map_categories(rows, table):
    for field, mapping in CATEGORY_FIELDS.get(table, {}).items():
        for row in rows[table]:
            value = row[field]
            if value is None:
                continue
            if value.lower() in mapping:
                set_value(table, row, field, mapping[value.lower()], "category_mapping")
            else:
                set_value(table, row, field, None, "unknown_category")


def parse_date(text, with_time):
    """Return (datetime or None, rule used). The rule is None for the normal source format."""
    time_part = " %H:%M" if with_time else ""

    value = try_parse(text, "%Y/%m/%d" + time_part)
    if value:
        return value, None

    # Timestamps marked as UTC are moved to local time (SAST = UTC + 2 hours)
    for suffix in ["Z", " UTC", " +00:00"]:
        if text.endswith(suffix):
            value = try_parse(text[:-len(suffix)], "%Y/%m/%d" + time_part)
            if value is None:
                return None, "invalid_date"
            return value + timedelta(hours=2), "utc_to_sast"

    if with_time:
        for fmt in ["%Y-%m-%dT%H:%M", "%d %b %Y %H:%M"]:
            value = try_parse(text, fmt)
            if value:
                return value, "date_format_converted"

    # DD/MM/YYYY or MM/DD/YYYY: only safe when one of the two numbers is above 12
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}.*", text):
        first, second = int(text[0:2]), int(text[3:5])
        if first > 12 or first == second:
            value, rule = try_parse(text, "%d/%m/%Y" + time_part), "day_first_date_converted"
        elif second > 12:
            value, rule = try_parse(text, "%m/%d/%Y" + time_part), "month_first_date_converted"
        else:
            return None, "ambiguous_date"
        if value is None:
            return None, "invalid_date"
        return value, rule

    return None, "invalid_date"


def clean_dates(rows, table):
    for field in DATE_FIELDS.get(table, []):
        with_time = field != "birth_date"
        out_format = "%Y-%m-%d %H:%M" if with_time else "%Y-%m-%d"
        for row in rows[table]:
            if row[field] is None:
                continue
            value, rule = parse_date(row[field], with_time)
            if value is None:
                set_value(table, row, field, None, rule)
            elif rule is None:
                row[field] = value.strftime(out_format)   # normal format, not logged
            else:
                set_value(table, row, field, value.strftime(out_format), rule)


def clean_temperature(row):
    value = row["temp_c"]
    if value is None:
        return
    number = value.replace("°C", "").replace("degC", "").replace("C", "").strip()
    set_value("triage", row, "temp_c", number, "unit_text_removed")

    try:
        temp = float(number)
    except ValueError:
        set_value("triage", row, "temp_c", None, "invalid_number")
        return

    # 90-110 is impossible in Celsius but normal in Fahrenheit
    if 90 <= temp <= 110:
        temp = round((temp - 32) * 5 / 9, 1)
        set_value("triage", row, "temp_c", f"{temp:.1f}", "fahrenheit_to_celsius")
    if not 30 <= temp <= 45:
        set_value("triage", row, "temp_c", None, "invalid_number")


def clean_triage_numbers(rows):
    for row in rows["triage"]:
        for field, (low, high) in VITAL_RANGES.items():
            value = row[field]
            if value is None:
                continue
            if not re.fullmatch(r"-?\d+", value) or not low <= int(value) <= high:
                set_value("triage", row, field, None, "invalid_number")

        if row["bp"] is not None and not re.fullmatch(r"\d{2,3}/\d{2,3}", row["bp"]):
            set_value("triage", row, "bp", None, "invalid_number")
        clean_temperature(row)


def load_cms(filename):
    codes = {}
    with open(CMS_DIR / filename, encoding="latin-1") as f:
        for line in f:
            code, _, description = line.rstrip("\n").partition(" ")
            codes[code] = description.strip()
    return codes


def fix_icd9_format(code):
    code = code.upper().replace("ICD9:", "").strip()

    # Put the dot back: 4280 -> 428.0, V3000 -> V30.00, E8120 -> E812.0
    if "." not in code:
        split_at = 4 if code.startswith("E") else 3
        if len(code) > split_at:
            code = code[:split_at] + "." + code[split_at:]

    # Numeric codes always have 3 digits before the dot: 38.9 -> 038.9, 42 -> 042
    if code[0].isdigit():
        before, dot, after = code.partition(".")
        code = before.zfill(3) + dot + after
    return code


def clean_icd9_codes(rows, cms_codes):
    for row in rows["diagnoses"]:
        if row["code"] is None:
            continue
        set_value("diagnoses", row, "code", fix_icd9_format(row["code"]), "icd9_format")
        if row["code"].replace(".", "") not in cms_codes:
            set_value("diagnoses", row, "code", None, "code_not_in_icd9")


def check_staff_references(rows):
    staff_ids = {row["staff_no"] for row in rows["staff"]}
    for table, fields in STAFF_FIELDS.items():
        for row in rows[table]:
            for field in fields:
                if row[field] is not None and row[field] not in staff_ids:
                    set_value(table, row, field, None, "broken_reference")


def check_required(rows, table):
    def find_problem(row):
        for field in REQUIRED[table]:
            if row[field] is None:
                rule = row["_why"].get(field, "missing_required")
                if rule == "placeholder_to_null":
                    rule = "missing_required"
                return rule, f"required field {field} unusable (original value {row['_raw'][field]!r})"
        return None

    keep_rows(rows, table, find_problem)


# ---------------------------------------------------------------------------
# Patients
# ---------------------------------------------------------------------------

def merge_duplicate_patients(rows):
    """Same name, birth date and sex = the same person registered twice. Keep the lowest ID."""
    kept_by_key = {}
    merge_map = {}
    for row in sorted(rows["patients"], key=lambda r: r["patient_no"]):
        key = (row["given"].lower(), row["surname"].lower(), row["birth_date"], row["sex"])
        if key in kept_by_key:
            merge_map[row["patient_no"]] = kept_by_key[key]["patient_no"]
        else:
            kept_by_key[key] = row

    rows["patients"] = [row for row in rows["patients"] if row["patient_no"] not in merge_map]
    for row in rows["admissions"]:
        for field in ["patient_no", "patient_ref"]:
            if row[field] in merge_map:
                set_value("admissions", row, field, merge_map[row[field]], "merged_duplicate_patient")
    return merge_map


def patients_to_review(rows):
    """Same name but a different birth date: probably different people, so not merged."""
    groups = {}
    for row in rows["patients"]:
        key = (row["given"].lower(), row["surname"].lower())
        groups.setdefault(key, []).append(row)

    review = []
    for group in groups.values():
        if len(group) > 1:
            for row in group:
                review.append({"patient_no": row["patient_no"], "given": row["given"],
                               "surname": row["surname"], "birth_date": row["birth_date"],
                               "note": "same name as another patient, different birth date; kept separate"})
    return review


# ---------------------------------------------------------------------------
# References and chronology
# ---------------------------------------------------------------------------

def remove_orphans(rows, raw_ids, table, field, parent_table):
    good_ids = {row[id_column(parent_table)] for row in rows[parent_table]}

    def find_problem(row):
        parent = row[field]
        if parent in good_ids:
            return None
        if parent in raw_ids[parent_table]:
            return "parent_rejected", f"{parent_table} {parent} was rejected"
        return "broken_reference", f"{field} {parent} does not exist"

    keep_rows(rows, table, find_problem)


def check_admissions(rows, raw_ids):
    def wrong_patient(row):
        if row["patient_ref"] != row["patient_no"]:
            return ("inconsistent_reference",
                    f"nested under patient {row['patient_no']} but ref says {row['patient_ref']}")
        return None

    keep_rows(rows, "admissions", wrong_patient)
    remove_orphans(rows, raw_ids, "admissions", "patient_no", "patients")

    # A birth date after an admission is wrong, and we can't know the real one
    birth = {row["patient_no"]: to_datetime(row["birth_date"]) for row in rows["patients"]}
    bad_patients = set()
    for row in rows["admissions"]:
        if to_datetime(row["admit_dt"]) < birth[row["patient_no"]]:
            bad_patients.add(row["patient_no"])

    keep_rows(rows, "patients", lambda row: ("chronology_error", "birth date is after an admission")
              if row["patient_no"] in bad_patients else None)
    remove_orphans(rows, raw_ids, "admissions", "patient_no", "patients")


def check_discharges(rows, raw_ids, raw_discharged):
    remove_orphans(rows, raw_ids, "discharges", "admission_no", "admissions")
    admit = {row["admission_no"]: row["admit_dt"] for row in rows["admissions"]}

    keep_rows(rows, "discharges", lambda row: ("chronology_error", "discharge is before admission")
              if row["discharge_dt"] < admit[row["admission_no"]] else None)

    discharged = {row["admission_no"] for row in rows["discharges"]}

    # Completed needs a valid discharge. Active must have no discharge at all, even a rejected
    # one, otherwise a discharged admission could stay in the data as "still in hospital".
    def status_problem(row):
        if row["status"] == "Completed" and row["admission_no"] not in discharged:
            return "status_discharge_mismatch", "status is Completed but there is no valid discharge"
        if row["status"] == "Active" and row["admission_no"] in raw_discharged:
            return "status_discharge_mismatch", "status is Active but there is a discharge record"
        return None

    keep_rows(rows, "admissions", status_problem)


def admission_periods(rows):
    """admission_no -> (admit time, discharge time or None if still in hospital)."""
    discharge = {row["admission_no"]: row["discharge_dt"] for row in rows["discharges"]}
    return {row["admission_no"]: (row["admit_dt"], discharge.get(row["admission_no"]))
            for row in rows["admissions"]}


def check_within_admission(rows, table, field, periods):
    # ISO date strings sort in time order, so they can be compared directly
    def find_problem(row):
        start, end = periods[row["admission_no"]]
        when = row[field]
        if when < start:
            return "chronology_error", f"{field} {when} is before admission ({start})"
        if end is not None and when > end:
            return "chronology_error", f"{field} {when} is after discharge ({end})"
        return None

    keep_rows(rows, table, find_problem)


def check_children(rows, raw_ids):
    periods = admission_periods(rows)
    child_tables = [("triage", "assessed_dt"), ("unit_stays", "in_dt"), ("diagnoses", "dx_dt"),
                    ("diagnostic_requests", "requested_dt"), ("procedures", "proc_dt"),
                    ("clinical_notes", "written_dt"), ("imaging", "performed_dt")]
    for table, field in child_tables:
        remove_orphans(rows, raw_ids, table, "admission_no", "admissions")
        check_within_admission(rows, table, field, periods)

    def stay_problem(row):
        end = periods[row["admission_no"]][1]
        if row["out_dt"] is None:
            return None
        if row["out_dt"] < row["in_dt"]:
            return "chronology_error", f"exit {row['out_dt']} is before entry {row['in_dt']}"
        if end is not None and row["out_dt"] > end:
            return "chronology_error", f"exit {row['out_dt']} is after discharge ({end})"
        return None

    keep_rows(rows, "unit_stays", stay_problem)

    remove_orphans(rows, raw_ids, "imaging", "request_no", "diagnostic_requests")
    requested = {row["request_no"]: row["requested_dt"] for row in rows["diagnostic_requests"]}
    keep_rows(rows, "imaging", lambda row: ("chronology_error", "performed before it was requested")
              if row["performed_dt"] < requested[row["request_no"]] else None)


def check_primary_diagnosis(rows):
    has_primary = {row["admission_no"] for row in rows["diagnoses"] if row["kind"] == "Primary"}
    keep_rows(rows, "admissions", lambda row: ("missing_primary_diagnosis",
                                               "completed admission has no valid primary diagnosis")
              if row["status"] == "Completed" and row["admission_no"] not in has_primary else None)


def remove_all_orphans(rows, raw_ids):
    """Run last: records whose parent was rejected in a later step are rejected too."""
    for table in ["triage", "unit_stays", "diagnoses", "diagnostic_requests", "procedures",
                  "discharges", "clinical_notes", "imaging"]:
        remove_orphans(rows, raw_ids, table, "admission_no", "admissions")
    remove_orphans(rows, raw_ids, "imaging", "request_no", "diagnostic_requests")


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def number_only(value):
    """P0125 -> 125, S007 -> 7. The source ID is kept in the source_id column."""
    if value is None:
        return None
    return str(int(re.sub(r"\D", "", value)))


def write_table(table, table_rows):
    output = []
    for row in table_rows:
        record = {key: value for key, value in row.items() if not key.startswith("_")}
        record.pop("patient_ref", None)          # same as patient_no after the checks
        record["source_id"] = row[id_column(table)]
        for column in ID_COLUMNS:
            if column in record:
                record[column] = number_only(record[column])
        record["source_system"] = SOURCE_SYSTEM
        record["continent"] = CONTINENT
        output.append(record)
    pd.DataFrame(output).to_csv(CLEAN_DIR / f"{table}.csv", index=False)


def disease_category(code):
    """ICD-9-CM chapter of a diagnosis code."""
    if code.startswith("V"):
        return "Supplementary factors (V codes)"
    if code.startswith("E"):
        return "External causes of injury (E codes)"
    chapters = [(139, "Infectious and parasitic diseases"), (239, "Neoplasms"),
                (279, "Endocrine, nutritional and metabolic diseases"), (289, "Diseases of the blood"),
                (319, "Mental disorders"), (389, "Nervous system and sense organs"),
                (459, "Circulatory system"), (519, "Respiratory system"), (579, "Digestive system"),
                (629, "Genitourinary system"), (679, "Pregnancy and childbirth"), (709, "Skin"),
                (739, "Musculoskeletal system"), (759, "Congenital anomalies"),
                (779, "Perinatal conditions"), (799, "Symptoms and ill-defined conditions"),
                (999, "Injury and poisoning")]
    number = int(code[:3])
    for last_code, name in chapters:
        if number <= last_code:
            return name


def icd9_dictionary(rows, cms_long, cms_short):
    codes = sorted({row["code"] for row in rows["diagnoses"]})
    return pd.DataFrame([{"icd9_code": code,
                          "short_description": cms_short[code.replace(".", "")],
                          "long_description": cms_long[code.replace(".", "")],
                          "disease_category": disease_category(code)} for code in codes])


def show(value):
    return "(null)" if pd.isna(value) else repr(value)


def write_summary(tables, malformed, rows, merge_map, review):
    log = pd.DataFrame(change_log, columns=["table", "record_id", "field", "old_value", "new_value", "rule"])
    rejected = pd.DataFrame(quarantine, columns=["table", "record_id", "rule", "reason", "raw"])

    counts = []
    for table in FIELDS:
        merged = len(merge_map) if table == "patients" else 0
        n_rejected = int((rejected["table"] == table).sum())
        n_malformed = int((malformed["table"] == table).sum())
        clean = len(rows[table])
        raw = len(tables[table]) + n_malformed
        counts.append({"table": table, "raw": raw, "malformed": n_malformed, "rejected": n_rejected,
                       "merged duplicates": merged, "clean": clean,
                       "check (raw - all others)": raw - n_malformed - n_rejected - merged - clean})
    counts = pd.DataFrame(counts)

    by_rule = rejected.groupby(["rule", "table"]).size().reset_index(name="records")
    changes = log.groupby("rule").size().reset_index(name="values changed")

    examples = []
    for rule, group in log.groupby("rule"):
        for _, change in group.head(2).iterrows():
            examples.append({"rule": rule, "record": f"{change['table']} {change['record_id']}",
                             "field": change["field"], "before": show(change["old_value"]),
                             "after": show(change["new_value"])})

    rejected_examples = rejected.groupby("rule").head(1)[["rule", "table", "record_id", "reason"]]

    total_raw = counts["raw"].sum()
    total_clean = counts["clean"].sum()
    lines = [
        "# Source C (Africa, XML) - Cleaning Summary\n",
        f"Source system `{SOURCE_SYSTEM}`, continent {CONTINENT}. All timestamps are local time "
        "SAST (UTC+02:00, no daylight saving); timestamps marked as UTC were converted by adding 2 hours. "
        "Output format: `YYYY-MM-DD HH:MM`, birth dates `YYYY-MM-DD`.\n",
        f"**{total_clean} of {total_raw} raw records ({total_clean / total_raw:.1%}) are clean and usable.**\n",
        "## Records per table\n",
        "`check` must be 0: every raw record is either clean, malformed, rejected or merged.\n",
        counts.to_markdown(index=False) + "\n",
        "## Rejected records by rule (see quarantine.csv)\n",
        by_rule.to_markdown(index=False) + "\n",
        "## Corrections by rule (see cleaning_log.csv)\n",
        "Plain dates already in the source format (`YYYY/MM/DD HH:MM`) were converted to ISO without "
        "being logged.\n",
        changes.to_markdown(index=False) + "\n",
        "## Before and after examples\n",
        pd.DataFrame(examples).to_markdown(index=False) + "\n",
        "## Example rejected records\n",
        rejected_examples.to_markdown(index=False) + "\n",
        "## Patients\n",
        f"- {len(merge_map)} duplicate registrations merged into the existing patient "
        "(same name, birth date and sex). See patient_merge_map.csv.\n",
        f"- {len(review)} patients share a name with another patient but have a different birth date. "
        "They were NOT merged. See patient_review.csv.\n",
    ]
    (CLEAN_DIR / "cleaning_summary.md").write_text("\n".join(lines), encoding="utf-8")
    log.to_csv(CLEAN_DIR / "cleaning_log.csv", index=False)
    rejected.to_csv(CLEAN_DIR / "quarantine.csv", index=False)
    return counts


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    tables, malformed = load_source()
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    rows = {}
    raw_ids = {}
    for table, df in tables.items():
        rows[table] = []
        for record in df.to_dict("records"):
            record["_raw"] = dict(record)
            record["_why"] = {}
            rows[table].append(record)
        raw_ids[table] = {record[id_column(table)] for record in rows[table]}

    raw_discharged = {row["admission_no"] for row in rows["discharges"]}
    cms_long = load_cms("CMS32_DESC_LONG_DX.txt")
    cms_short = load_cms("CMS32_DESC_SHORT_DX.txt")

    for table in FIELDS:
        remove_exact_duplicates(rows, table)
        clean_text(rows, table)
        map_categories(rows, table)
        clean_dates(rows, table)
    fix_name_case(rows)
    clean_triage_numbers(rows)
    clean_icd9_codes(rows, cms_long)
    check_staff_references(rows)
    for table in FIELDS:
        check_required(rows, table)

    merge_map = merge_duplicate_patients(rows)
    review = patients_to_review(rows)
    check_admissions(rows, raw_ids)
    check_discharges(rows, raw_ids, raw_discharged)
    check_children(rows, raw_ids)
    check_primary_diagnosis(rows)
    remove_all_orphans(rows, raw_ids)

    for table in FIELDS:
        write_table(table, rows[table])
    pd.DataFrame([{"duplicate_patient_no": dup, "kept_patient_no": kept} for dup, kept in merge_map.items()],
                 columns=["duplicate_patient_no", "kept_patient_no"]).to_csv(
        CLEAN_DIR / "patient_merge_map.csv", index=False)
    pd.DataFrame(review, columns=["patient_no", "given", "surname", "birth_date", "note"]).to_csv(
        CLEAN_DIR / "patient_review.csv", index=False)
    icd9_dictionary(rows, cms_long, cms_short).to_csv(CLEAN_DIR / "icd9_dictionary.csv", index=False)

    counts = write_summary(tables, malformed, rows, merge_map, review)
    print(counts.to_string(index=False))
    print(f"\nRejected: {len(quarantine)}   Logged changes: {len(change_log)}")
    print(f"Outputs written to {CLEAN_DIR}")


if __name__ == "__main__":
    main()
