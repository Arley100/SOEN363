"""
check_planted_defects.py - did the cleaning catch the problems we planted?

For every row of raw/planted_defects.csv, looks up what happened to that record:
  malformed   - not loaded (out/malformed_records.csv)
  rejected    - in out/clean/quarantine.csv
  merged      - duplicate patient merged (out/clean/patient_merge_map.csv)
  review      - same-name patient flagged, not merged (out/clean/patient_review.csv)
  corrected   - value changed in out/clean/cleaning_log.csv
  not caught  - none of the above

Run after clean_xml_source.py:  python check_planted_defects.py
Output: out/clean/planted_defects_check.csv
"""

from pathlib import Path

import pandas as pd

from xml_loader import FIELDS

HERE = Path(__file__).parent
CLEAN_DIR = HERE / "out" / "clean"

ENTITY_TO_TABLE = {
    "patient": "patients", "admission": "admissions", "triage": "triage", "stay": "unit_stays",
    "dx": "diagnoses", "order": "diagnostic_requests", "imaging": "imaging",
    "proc": "procedures", "discharge": "discharges", "note": "clinical_notes", "staff": "staff",
}


def column_for(table, xml_field):
    """XML path used in planted_defects.csv -> column name used by the cleaner."""
    for column, path in FIELDS[table].items():
        if path == xml_field:
            return column
    return None


def main():
    planted = pd.read_csv(HERE / "raw" / "planted_defects.csv", dtype=str, keep_default_na=False)
    malformed = pd.read_csv(HERE / "out" / "malformed_records.csv", dtype=str, keep_default_na=False)
    rejected = pd.read_csv(CLEAN_DIR / "quarantine.csv", dtype=str, keep_default_na=False)
    log = pd.read_csv(CLEAN_DIR / "cleaning_log.csv", dtype=str, keep_default_na=False)
    merged = pd.read_csv(CLEAN_DIR / "patient_merge_map.csv", dtype=str)
    review = pd.read_csv(CLEAN_DIR / "patient_review.csv", dtype=str)

    results = []
    for _, defect in planted.iterrows():
        table = ENTITY_TO_TABLE[defect["entity"]]
        record_id = defect["record_id"]
        column = column_for(table, defect["field"])

        rejected_rows = rejected[(rejected["table"] == table) & (rejected["record_id"] == record_id)]
        log_rows = log[(log["table"] == table) & (log["record_id"] == record_id)]
        if column is not None:
            log_rows = log_rows[log_rows["field"] == column]

        # A malformed record's ID is missing or garbled, so it is matched by table instead of ID
        if defect["defect_type"] == "malformed_record":
            found = ((malformed["table"] == table) & ~malformed["reason"].str.startswith("inside")).any()
            outcome = "malformed" if found else "not caught"
        elif record_id in set(malformed["record_id"]):
            outcome = "malformed"
        elif len(rejected_rows) > 0:
            outcome = "rejected: " + rejected_rows.iloc[0]["rule"]
        elif record_id in set(merged["duplicate_patient_no"]):
            outcome = "merged"
        elif table == "patients" and record_id in set(review["patient_no"]):
            outcome = "review"
        elif len(log_rows) > 0:
            outcome = "corrected: " + ", ".join(sorted(set(log_rows["rule"])))
        elif defect["defect_type"] == "missing_optional" and "<element missing>" in defect["description"]:
            outcome = "kept as null (nothing to change)"
        else:
            outcome = "not caught"
        results.append({**defect, "outcome": outcome})

    results = pd.DataFrame(results)
    results.to_csv(CLEAN_DIR / "planted_defects_check.csv", index=False)

    results["result"] = results["outcome"].str.split(":").str[0]
    summary = pd.crosstab(results["defect_type"], results["result"], margins=True, margins_name="total")
    print(summary.to_string())

    missed = results[results["result"] == "not caught"]
    print(f"\nNot caught: {len(missed)} of {len(results)}")
    if len(missed) > 0:
        print(missed[["entity", "record_id", "field", "defect_type", "description"]].to_string(index=False))


if __name__ == "__main__":
    main()
