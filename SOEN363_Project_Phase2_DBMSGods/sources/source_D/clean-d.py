# Read, clean and standardize Source D before integration
from pathlib import Path
import json
import pandas as pd

SOURCE_FOLDER = Path(__file__).resolve().parent

# Columns and required fields from our common schema
FIELDS = {'patients': ['patient_id',
              'first_name',
              'last_name',
              'date_of_birth',
              'date_of_death',
              'gender',
              'address',
              'phone_number',
              'emergency_contact_name',
              'emergency_contact_phone',
              'life_status'],
 'staff': ['staff_id', 'first_name', 'last_name'],
 'icd9_dictionary': ['icd9_code', 'short_description', 'long_description', 'disease_category'],
 'admissions': ['admission_id',
                'patient_id',
                'admitting_professional_id',
                'admission_datetime',
                'admission_type',
                'admission_source',
                'reason_for_visit',
                'current_condition',
                'insurance_info',
                'admission_status'],
 'triage_assessments': ['triage_id',
                        'admission_id',
                        'nurse_id',
                        'assessment_datetime',
                        'blood_pressure',
                        'heart_rate',
                        'respiratory_rate',
                        'body_temperature',
                        'oxygen_saturation',
                        'pain_level',
                        'reported_symptoms',
                        'known_allergies',
                        'current_medications',
                        'triage_priority_level'],
 'unit_stays': ['stay_id',
                'admission_id',
                'attending_staff_id',
                'unit_type',
                'ward_name',
                'room_number',
                'bed_number',
                'entry_datetime',
                'exit_datetime',
                'transfer_reason'],
 'diagnostic_orders': ['order_id',
                       'admission_id',
                       'ordering_doctor_id',
                       'requested_date_time',
                       'reason_for_examination',
                       'priority',
                       'order_status'],
 'diagnostic_examinations': ['examination_id', 'examination_type', 'order_id'],
 'radiology_examinations': ['exam_id',
                            'technician_id',
                            'examined_datetime',
                            'examination_type',
                            'body_area',
                            'exam_status',
                            'image_url',
                            'report'],
 'surgical_procedures': ['procedure_id', 'admission_id', 'procedure_name', 'procedure_date_time'],
 'diagnoses': ['diagnosis_id',
               'admission_id',
               'icd9_code',
               'diagnosing_doctor_id',
               'diagnosis_datetime',
               'diagnosis_type'],
 'clinical_notes': ['note_id',
                    'admission_id',
                    'author_staff_id',
                    'note_type',
                    'creation_datetime',
                    'note_content',
                    'symptoms',
                    'physical_examination',
                    'initial_findings',
                    'suspected_condition',
                    'initial_treatment_plan',
                    'planned_examinations'],
 'discharge_records': ['discharge_id',
                       'admission_id',
                       'discharging_physician_id',
                       'discharge_datetime',
                       'discharge_destination',
                       'condition_at_discharge',
                       'prescribed_medications',
                       'followup_instructions',
                       'followup_appointments']}
REQUIRED = {'patients': ['patient_id', 'first_name', 'last_name', 'date_of_birth', 'gender', 'life_status'],
 'staff': ['staff_id', 'first_name', 'last_name'],
 'icd9_dictionary': ['icd9_code', 'short_description'],
 'admissions': ['admission_id',
                'patient_id',
                'admission_datetime',
                'admission_type',
                'admission_status'],
 'triage_assessments': ['triage_id',
                        'admission_id',
                        'nurse_id',
                        'assessment_datetime',
                        'triage_priority_level'],
 'unit_stays': ['stay_id', 'admission_id', 'attending_staff_id', 'unit_type', 'entry_datetime'],
 'diagnostic_orders': ['order_id', 'admission_id', 'ordering_doctor_id', 'requested_date_time'],
 'diagnostic_examinations': ['examination_id', 'examination_type', 'order_id'],
 'radiology_examinations': ['exam_id', 'technician_id', 'examined_datetime', 'examination_type'],
 'surgical_procedures': ['procedure_id', 'admission_id', 'procedure_name', 'procedure_date_time'],
 'diagnoses': ['diagnosis_id',
               'admission_id',
               'icd9_code',
               'diagnosing_doctor_id',
               'diagnosis_datetime',
               'diagnosis_type'],
 'clinical_notes': ['note_id', 'admission_id', 'author_staff_id', 'note_type', 'creation_datetime'],
 'discharge_records': ['discharge_id',
                       'admission_id',
                       'discharging_physician_id',
                       'discharge_datetime',
                       'discharge_destination']}
REFERENCES = {'patients': [],
 'staff': [],
 'icd9_dictionary': [],
 'admissions': [('admitting_professional_id', 'staff', 'staff_id'),
                ('patient_id', 'patients', 'patient_id')],
 'triage_assessments': [('nurse_id', 'staff', 'staff_id'),
                        ('admission_id', 'admissions', 'admission_id')],
 'unit_stays': [('attending_staff_id', 'staff', 'staff_id'),
                ('admission_id', 'admissions', 'admission_id')],
 'diagnostic_orders': [('ordering_doctor_id', 'staff', 'staff_id'),
                       ('admission_id', 'admissions', 'admission_id')],
 'diagnostic_examinations': [('order_id', 'diagnostic_orders', 'order_id')],
 'radiology_examinations': [('technician_id', 'staff', 'staff_id'),
                            ('exam_id', 'diagnostic_examinations', 'examination_id')],
 'surgical_procedures': [('admission_id', 'admissions', 'admission_id')],
 'diagnoses': [('diagnosing_doctor_id', 'staff', 'staff_id'),
               ('icd9_code', 'icd9_dictionary', 'icd9_code'),
               ('admission_id', 'admissions', 'admission_id')],
 'clinical_notes': [('author_staff_id', 'staff', 'staff_id'),
                    ('admission_id', 'admissions', 'admission_id')],
 'discharge_records': [('discharging_physician_id', 'staff', 'staff_id'),
                       ('admission_id', 'admissions', 'admission_id')]}

# Standardize the labels used by the other three sources
LABELS = {
    "gender": {"male": "Male", "female": "Female", "other": "Other", "undefined": "Other"},
    "life_status": {"alive": "Alive", "deceased": "Deceased"},
    "admission_type": {v.lower(): v for v in ["Emergency", "Urgent", "Elective", "Outpatient", "Newborn"]},
    "admission_status": {"completed": "Completed", "active": "Active"},
    "unit_type": {v.lower(): v for v in ["ED", "CCU", "ICU", "General Ward"]},
    "diagnosis_type": {"primary": "Primary", "secondary": "Secondary"},
    "triage_priority_level": {"emergency": "Critical", "high": "High", "medium": "Medium", "low": "Low", "non-urgent": "Non-urgent"},
    "priority": {"emergency": "STAT", "routine": "Routine", "urgent": "Urgent"},
    "examination_type": {"radiologyexamination": "RadiologyExamination", "chest x-ray": "X-Ray", "ct scan": "CT", "ultrasound": "Ultrasound"}
}


def main():
    raw = json.loads((SOURCE_FOLDER / "continent-d.json").read_text(encoding="utf-8"))
    data = {}
    quarantine = []
    changes = []

    def reject(entity, index, reason):
        quarantine.append({"entity": entity, "raw_index": index, "reason": reason,
                           "raw_record": raw[entity][index]})

    # Standardize each entity without replacing original identifiers
    for entity, columns in FIELDS.items():
        accepted = []
        seen = {}
        key = columns[0]
        for index, original in enumerate(raw[entity]):
            row = {column: original.get(column) for column in columns}
            try:
                for column, value in row.items():
                    if isinstance(value, str):
                        value = value.strip()
                        if not value:
                            value = None
                    if value is not None and column.endswith("_id"):
                        number = float(value)
                        if not number.is_integer() or number < 0:
                            raise ValueError("Invalid identifier " + column)
                        value = str(int(number))
                    if value is not None and column in LABELS:
                        value = LABELS[column].get(str(value).lower())
                        if value is None:
                            raise ValueError("Unknown label " + column)
                    if value is not None and column in ("date_of_birth", "date_of_death"):
                        value = pd.Timestamp(value).strftime("%Y-%m-%d")
                    elif value is not None and ("datetime" in column or "date_time" in column):
                        timestamp = pd.Timestamp(value)
                        if timestamp.tzinfo is None:
                            timestamp = timestamp.tz_localize("Brazil/West", ambiguous="raise", nonexistent="raise")
                        value = timestamp.tz_convert("UTC").strftime("%Y-%m-%d %H:%M:%S")
                    row[column] = value
                for column in REQUIRED[entity]:
                    if row[column] is None:
                        raise ValueError("Missing required field " + column)
                if key == "icd9_code":
                    row[key] = str(row[key])
                if row[key] in seen:
                    reason = "Exact duplicate identifier" if row == seen[row[key]] else "Conflicting duplicate identifier"
                    raise ValueError(reason)
                if entity == "patients":
                    if row["date_of_death"] and row["date_of_death"] < row["date_of_birth"]:
                        raise ValueError("Death before birth")
                    if row["life_status"] == "Alive" and row["date_of_death"]:
                        raise ValueError("Living patient has a death date")
                if entity == "triage_assessments":
                    for column, limits in {"pain_level": (0,10), "heart_rate": (20,250), "respiratory_rate": (4,60), "oxygen_saturation": (50,100), "body_temperature": (30,45)}.items():
                        if row[column] is not None:
                            try:
                                value = float(row[column])
                                if not limits[0] <= value <= limits[1]:
                                    raise ValueError()
                                row[column] = value if column == "body_temperature" else int(value)
                            except (TypeError, ValueError):
                                changes.append({"entity": entity, "source_local_id": row[key], "field": column, "reason": "Invalid optional measurement set to NULL", "original": row[column]})
                                row[column] = None
                seen[row[key]] = row.copy()
                row["source_local_id"] = row[key]
                row["raw_index"] = index
                accepted.append(row)
            except (ValueError, TypeError, OverflowError) as error:
                reject(entity, index, str(error))
        data[entity] = accepted

    # Resolve invalid parent references and chronology until no more records are removed
    changed = True
    while changed:
        changed = False
        lookups = {entity: {row[FIELDS[entity][0]]: row for row in rows} for entity, rows in data.items()}
        discharges = {r["admission_id"]: r for r in data["discharge_records"]}
        primary = {r["admission_id"] for r in data["diagnoses"] if r["diagnosis_type"] == "Primary"}
        for entity, rows in data.items():
            accepted = []
            discharge_seen = set()
            for row in rows:
                reason = None
                for column, parent, parent_key in REFERENCES[entity]:
                    if row[column] is not None and row[column] not in lookups[parent]:
                        reason = "Missing parent for " + column
                        break
                admission = lookups["admissions"].get(row.get("admission_id"))
                if entity == "radiology_examinations":
                    examination = lookups["diagnostic_examinations"].get(row["exam_id"], {})
                    order = lookups["diagnostic_orders"].get(examination.get("order_id"), {})
                    admission = lookups["admissions"].get(order.get("admission_id"))
                    if order and row["examined_datetime"] < order["requested_date_time"]:
                        reason = "Examination before its order"
                if entity == "diagnostic_examinations" and row["examination_id"] not in lookups["radiology_examinations"]:
                    reason = "Missing radiology detail"
                if admission:
                    start = admission["admission_datetime"]
                    discharge = discharges.get(admission["admission_id"])
                    end = discharge["discharge_datetime"] if discharge else None
                    for column in [c for c in row if "datetime" in c or "date_time" in c]:
                        value = row[column]
                        if value and (value < start or (end and value > end)):
                            reason = "Event outside admission period: " + column
                    if entity == "unit_stays" and row["exit_datetime"] and row["exit_datetime"] <= row["entry_datetime"]:
                        reason = "Unit exit must follow entry"
                    if entity == "discharge_records":
                        if row["discharge_datetime"] <= start:
                            reason = "Discharge must follow admission"
                        if row["admission_id"] in discharge_seen:
                            reason = "Multiple discharges for one admission"
                        discharge_seen.add(row["admission_id"])
                    if entity == "admissions":
                        if row["admission_status"] == "Completed" and (not discharge or row["admission_id"] not in primary):
                            reason = "Completed admission missing discharge or primary diagnosis"
                        if row["admission_status"] == "Active" and discharge:
                            reason = "Active admission has a discharge"
                if reason:
                    reject(entity, row["raw_index"], reason)
                    changed = True
                else:
                    accepted.append(row)
            data[entity] = accepted

    # Reuse official ICD-9 descriptions so shared codes have consistent titles
    reference = pd.read_csv(SOURCE_FOLDER.parent / "source_A/reference/icd9cm_reference.csv", dtype=str).fillna("").set_index("icd9_code").to_dict("index")
    for row in data["icd9_dictionary"]:
        code = row["icd9_code"]
        if code not in reference:
            raise ValueError("ICD-9 code missing from the reference: " + code)
        for column in ["short_description", "long_description"]:
            value = reference[code][column] or None
            if value != row[column]:
                changes.append({"entity": "icd9_dictionary", "source_local_id": code, "field": column, "reason": "Use official ICD-9 description", "original": row[column]})
                row[column] = value

    # Combine each radiology record with its general examination record for our loader
    examinations = {r["examination_id"]: r for r in data["diagnostic_examinations"]}
    for row in data["radiology_examinations"]:
        row["order_id"] = examinations[row["exam_id"]]["order_id"]
    names = {"icd9_dictionary": "icd9", "triage_assessments": "triage", "diagnostic_orders": "orders", "radiology_examinations": "exams", "surgical_procedures": "procedures", "clinical_notes": "notes", "discharge_records": "discharges"}
    entities = {names.get(k,k): v for k,v in data.items() if k != "diagnostic_examinations"}
    export = {"source": {"code": "D", "continent": "South America", "raw_format": "JSON", "cleaned_timestamp_zone": "UTC", "naive_timestamp_zone": "Brazil/West"}, "entities": entities}
    output = SOURCE_FOLDER / "cleaned"
    output.mkdir(exist_ok=True)
    (output / "source_D.json").write_text(json.dumps(export, ensure_ascii=False, indent=2), encoding="utf-8")
    (output / "quarantine.json").write_text(json.dumps(quarantine, ensure_ascii=False, indent=2), encoding="utf-8")
    pd.DataFrame(changes).to_csv(output / "standardization.csv", index=False)
    counts = [{"entity": k, "raw_records": len(raw[k]), "accepted_records": len(data[k]), "quarantined_records": sum(r["entity"] == k for r in quarantine)} for k in FIELDS]
    pd.DataFrame(counts).to_csv(output / "cleaning_counts.csv", index=False)
    print(pd.DataFrame(counts).to_string(index=False))
    print("Source D cleaned JSON exported with original IDs")


if __name__ == "__main__":
    main()
