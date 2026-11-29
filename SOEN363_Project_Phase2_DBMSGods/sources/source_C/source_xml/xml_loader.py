"""
xml_loader.py - Task 1: load Source C (Africa, XML) into pandas tables.

Files read from raw/:
  hospital_records.xml  Patient > Admissions > Admission > (Triage, WardStays/Stay,
                        Diagnoses/Dx, Investigations/Request > Imaging,
                        Theatre/Procedure, Discharge)
  clinical_notes.xml    Note elements, each pointing to an admission with @admission
  staff.xml             Member elements

Every nested record gets the ID of its parent as an extra column
(e.g. a diagnosis gets admission_no) so the tables can be joined later.

A record is malformed if its ID attribute is missing or not in the expected
format. Malformed records are not loaded; they are written to
out/malformed_records.csv together with any records nested inside them.

Run on its own to see the counts:  python xml_loader.py
"""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

RAW_DIR = Path(__file__).parent / "raw"
OUT_DIR = Path(__file__).parent / "out"

# For each table: column name -> where the value is in the XML element.
# "@x" is an attribute, "A/B" is a nested element. The first column is the record ID.
FIELDS = {
    "staff": {
        "staff_no": "@staffNo", "given": "Name/Given", "surname": "Name/Surname",
        "role": "Role", "department": "Department",
    },
    "patients": {
        "patient_no": "@patientNo", "given": "Name/Given", "surname": "Name/Surname",
        "birth_date": "BirthDate", "sex": "Sex", "address": "Contact/Address",
        "cell": "Contact/Cell", "kin_name": "NextOfKin/@name", "kin_cell": "NextOfKin/@cell",
        "vital_status": "VitalStatus",
    },
    "admissions": {
        "admission_no": "@admissionNo", "patient_ref": "@ref", "admit_dt": "AdmitDT",
        "category": "Category", "arrived_via": "ArrivedVia", "complaint": "Complaint",
        "medical_aid": "MedicalAid", "status": "Status",
    },
    "triage": {
        "triage_no": "@triageNo", "nurse": "@nurse", "assessed_dt": "AssessedDT", "bp": "BP",
        "pulse": "Pulse", "resp_rate": "RespRate", "temp_c": "TempC", "spo2": "SpO2",
        "pain": "Pain", "symptoms": "Symptoms", "allergies": "Allergies",
        "current_meds": "CurrentMeds", "sats": "SATS",
    },
    "unit_stays": {
        "stay_no": "@stayNo", "doctor": "@doctor", "unit": "Unit", "ward": "Ward",
        "room": "Room", "bed": "Bed", "in_dt": "InDT", "out_dt": "OutDT",
        "transfer_reason": "TransferReason",
    },
    "diagnoses": {
        "dx_no": "@dxNo", "doctor": "@doctor", "kind": "@kind", "code": "Code", "dx_dt": "DxDT",
    },
    "diagnostic_requests": {
        "request_no": "@requestNo", "doctor": "@doctor", "priority": "@priority",
        "requested_dt": "RequestedDT", "reason": "Reason", "status": "Status",
    },
    "imaging": {
        "imaging_no": "@imagingNo", "radiographer": "@radiographer", "modality": "Modality",
        "body_part": "BodyPart", "performed_dt": "PerformedDT", "status": "Status",
        "image_ref": "ImageRef", "report": "Report",
    },
    "procedures": {
        "proc_no": "@procNo", "surgeon": "@surgeon", "proc_code": "ProcCode",
        "proc_name": "ProcName", "proc_dt": "ProcDT",
    },
    "discharges": {
        "discharge_no": "@dischargeNo", "doctor": "@doctor", "discharge_dt": "DischargeDT",
        "destination": "Destination", "condition": "Condition", "medication": "Medication",
        "follow_up": "FollowUp", "appointments": "Appointments",
    },
    "clinical_notes": {
        "note_no": "@noteNo", "admission_no": "@admission", "author": "@author",
        "note_type": "Type", "written_dt": "WrittenDT", "text": "Text",
        "planned_investigations": "PlannedInvestigations",
    },
}

ID_FORMAT = {
    "staff": r"S\d{3}", "patients": r"P\d{4}", "admissions": r"A\d{5}", "triage": r"T\d{5}",
    "unit_stays": r"W\d{5}", "diagnoses": r"D\d{5}", "diagnostic_requests": r"R\d{5}",
    "imaging": r"I\d{5}", "procedures": r"OP\d{4}", "discharges": r"X\d{5}",
    "clinical_notes": r"N\d{5}",
}

# XML tag -> table, used to log the records nested inside a malformed record
RECORD_TAGS = {
    "Patient": "patients", "Admission": "admissions", "Triage": "triage", "Stay": "unit_stays",
    "Dx": "diagnoses", "Request": "diagnostic_requests", "Imaging": "imaging",
    "Procedure": "procedures", "Discharge": "discharges",
}

# Records directly inside an Admission (Request is handled separately because it contains Imaging)
ADMISSION_CHILDREN = [
    ("triage", "Triage"),
    ("unit_stays", "WardStays/Stay"),
    ("diagnoses", "Diagnoses/Dx"),
    ("procedures", "Theatre/Procedure"),
    ("discharges", "Discharge"),
]


def id_column(table):
    return list(FIELDS[table])[0]


def read_value(element, path):
    """Return the text or attribute at path, None if it is not there, "" if it is empty."""
    parts = path.split("/")
    node = element
    for part in parts[:-1]:
        node = node.find(part)
        if node is None:
            return None

    last = parts[-1]
    if last.startswith("@"):
        return node.get(last[1:])

    child = node.find(last)
    if child is None:
        return None
    if child.text is None:
        return ""
    return child.text


def read_record(element, table):
    record = {}
    for column, path in FIELDS[table].items():
        record[column] = read_value(element, path)
    return record


def has_valid_id(record, table):
    record_id = record[id_column(table)]
    return record_id is not None and re.fullmatch(ID_FORMAT[table], record_id) is not None


def log_malformed(malformed, element, table, file_name, reason):
    xml_text = " ".join(ET.tostring(element, encoding="unicode").split())
    malformed.append({
        "file": file_name,
        "table": table,
        "record_id": read_value(element, FIELDS[table][id_column(table)]),
        "reason": reason,
        "xml": xml_text[:300],
    })


def log_bad_record(malformed, element, table, file_name):
    """Log a record with a bad ID, plus everything nested inside it."""
    record_id = read_value(element, FIELDS[table][id_column(table)])
    if record_id is None:
        reason = "ID attribute missing"
    else:
        reason = "ID not in the expected format"
    log_malformed(malformed, element, table, file_name, reason)

    for child in element.iter():
        if child is not element and child.tag in RECORD_TAGS:
            log_malformed(malformed, child, RECORD_TAGS[child.tag], file_name,
                          f"inside malformed {table} record")


def add_child(rows, malformed, element, table, admission_no):
    record = read_record(element, table)
    if not has_valid_id(record, table):
        log_bad_record(malformed, element, table, "hospital_records.xml")
        return None
    record["admission_no"] = admission_no
    rows[table].append(record)
    return record


def load_hospital_records(rows, malformed):
    root = ET.parse(RAW_DIR / "hospital_records.xml").getroot()

    for patient_el in root.findall("Patient"):
        patient = read_record(patient_el, "patients")
        if not has_valid_id(patient, "patients"):
            log_bad_record(malformed, patient_el, "patients", "hospital_records.xml")
            continue
        rows["patients"].append(patient)

        for admission_el in patient_el.findall("Admissions/Admission"):
            admission = read_record(admission_el, "admissions")
            admission["patient_no"] = patient["patient_no"]
            if not has_valid_id(admission, "admissions"):
                log_bad_record(malformed, admission_el, "admissions", "hospital_records.xml")
                continue
            rows["admissions"].append(admission)
            admission_no = admission["admission_no"]

            for table, path in ADMISSION_CHILDREN:
                for child_el in admission_el.findall(path):
                    add_child(rows, malformed, child_el, table, admission_no)

            for request_el in admission_el.findall("Investigations/Request"):
                request = add_child(rows, malformed, request_el, "diagnostic_requests", admission_no)
                if request is None:
                    continue
                for imaging_el in request_el.findall("Imaging"):
                    image = add_child(rows, malformed, imaging_el, "imaging", admission_no)
                    if image is not None:
                        image["request_no"] = request["request_no"]


def load_flat_file(rows, malformed, file_name, tag, table):
    root = ET.parse(RAW_DIR / file_name).getroot()
    for element in root.findall(tag):
        record = read_record(element, table)
        if has_valid_id(record, table):
            rows[table].append(record)
        else:
            log_bad_record(malformed, element, table, file_name)


def load_source():
    """Load all three files. Returns (dict of DataFrames, DataFrame of malformed records)."""
    rows = {table: [] for table in FIELDS}
    malformed = []

    load_flat_file(rows, malformed, "staff.xml", "Member", "staff")
    load_hospital_records(rows, malformed)
    load_flat_file(rows, malformed, "clinical_notes.xml", "Note", "clinical_notes")

    tables = {}
    for table, table_rows in rows.items():
        tables[table] = pd.DataFrame(table_rows, dtype=object)

    malformed_df = pd.DataFrame(malformed, columns=["file", "table", "record_id", "reason", "xml"])
    return tables, malformed_df


def main():
    tables, malformed = load_source()
    OUT_DIR.mkdir(exist_ok=True)
    malformed.to_csv(OUT_DIR / "malformed_records.csv", index=False)

    for table, df in tables.items():
        bad = (malformed["table"] == table).sum()
        print(f"{table:<20} loaded {len(df):>5}   malformed {bad:>3}")
    print(f"\nMalformed records written to {OUT_DIR / 'malformed_records.csv'}")


if __name__ == "__main__":
    main()
