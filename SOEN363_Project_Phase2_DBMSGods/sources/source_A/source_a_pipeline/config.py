"""Configuration: source metadata, field mappings, label mappings and cleaning rules."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "output"
DB_PATH = OUT / "hospital_integrated.db"
SCHEMA = ROOT / "sql" / "schema_v2.sql"
ICD9_REFERENCE = ROOT / "reference" / "icd9cm_reference.csv"
PIPELINE_VERSION = "2.0.0"

SOURCES = {
    "A": dict(id=1, dir="source_A_europe", hospital="Dublin Community Hospital", continent="Europe",
              country="Ireland", fmt="TXT", tz="Europe/Dublin"),
    "B": dict(id=2, dir="source_B_europe", hospital="Hopital Saint-Laurent", continent="Europe",
              country="France", fmt="CSV", tz="Europe/Paris"),
    "C": dict(id=3, dir="source_C_asia", hospital="Sakura Medical Center", continent="Asia",
              country="Japan", fmt="XML", tz="Asia/Tokyo"),
    "D": dict(id=4, dir="source_D_africa", hospital="Highveld Regional Hospital", continent="Africa",
              country="South Africa", fmt="JSON", tz="Africa/Johannesburg"),
}

ENTITIES = ["staff", "icd9", "patients", "admissions", "discharges", "triage", "unit_stays",
            "orders", "exams", "procedures", "diagnoses", "notes"]
PRIMARY_KEY = {"staff": "staff_id", "icd9": "icd9_code", "patients": "patient_id", "admissions": "admission_id",
               "discharges": "discharge_id", "triage": "triage_id", "unit_stays": "stay_id", "orders": "order_id",
               "exams": "exam_id", "procedures": "procedure_id", "diagnoses": "diagnosis_id", "notes": "note_id"}

# Values that mean "missing" in at least one source (compared case-insensitively after trimming).
MISSING_TOKENS = {"", "n/a", "na", "null", "none", "unknown", "-", "--"}

# --------------------------------------------------------------------------- field maps
# source field name -> common (canonical) field name
FIELD_MAP = {
    "A": {
        "patients": {"PAT_ID": "patient_id", "LAST_NAME": "last_name", "FIRST_NAME": "first_name", "DOB": "date_of_birth",
                     "SEX": "gender", "STREET_ADDRESS": "address", "PHONE": "phone_number", "EMERG_CONTACT": "emergency_contact_name",
                     "EMERG_PHONE": "emergency_contact_phone", "VITAL_STATUS": "life_status", "DEATH_DT": "date_of_death"},
        "staff": {"STAFF_ID": "staff_id", "LAST_NAME": "last_name", "FIRST_NAME": "first_name", "POSITION": "role"},
        "icd9": {"ICD9_CD": "icd9_code", "SHORT_TITLE": "short_description", "LONG_TITLE": "long_description"},
        "admissions": {"ADM_ID": "admission_id", "PAT_ID": "patient_id", "ADMIT_DT": "admission_datetime", "ADM_TYPE": "admission_type",
                       "ADM_SOURCE": "admission_source", "REASON": "reason_for_visit", "INSURANCE": "insurance_info",
                       "STATUS": "admission_status", "CONDITION": "current_condition", "ADMITTING_MD": "admitting_professional_id"},
        "triage": {"TRIAGE_ID": "triage_id", "ADM_ID": "admission_id", "RN_ID": "nurse_id", "TRIAGE_DT": "assessment_datetime",
                   "BP": "blood_pressure", "HR": "heart_rate", "RR": "respiratory_rate", "TEMP_F": "body_temperature",
                   "SPO2": "oxygen_saturation", "PAIN": "pain_level", "SYMPTOMS": "reported_symptoms", "ALLERGIES": "known_allergies",
                   "MEDS": "current_medications", "CTAS": "triage_priority_level"},
        "unit_stays": {"STAY_ID": "stay_id", "ADM_ID": "admission_id", "ATTENDING_ID": "attending_staff_id", "UNIT": "unit_type",
                       "WARD": "ward_name", "ROOM": "room_number", "BED": "bed_number", "IN_DT": "entry_datetime",
                       "OUT_DT": "exit_datetime", "TRANSFER_REASON": "transfer_reason"},
        "orders": {"ORDER_ID": "order_id", "ADM_ID": "admission_id", "ORDERING_MD": "ordering_doctor_id", "ORDER_DT": "requested_date_time",
                   "REASON": "reason_for_examination", "PRIORITY": "priority", "STATUS": "order_status"},
        "exams": {"EXAM_ID": "exam_id", "ORDER_ID": "order_id", "TECH_ID": "technician_id", "EXAM_DT": "examined_datetime",
                  "MODALITY": "examination_type", "BODY_PART": "body_area", "EXAM_STATUS": "exam_status", "IMAGE_URL": "image_url",
                  "REPORT_TEXT": "report"},
        "procedures": {"PROC_ID": "procedure_id", "ADM_ID": "admission_id", "PROC_NAME": "procedure_name", "PROC_DT": "procedure_date_time"},
        "diagnoses": {"DX_ID": "diagnosis_id", "ADM_ID": "admission_id", "ICD9_CD": "icd9_code", "DX_MD": "diagnosing_doctor_id",
                      "DX_DT": "diagnosis_datetime", "DX_SEQ": "diagnosis_type"},
        "notes": {"NOTE_ID": "note_id", "ADM_ID": "admission_id", "AUTHOR_ID": "author_staff_id", "NOTE_TYPE": "note_type",
                  "NOTE_DT": "creation_datetime", "NOTE_TEXT": "note_content", "PLANNED_EXAMS": "planned_examinations",
                  "SYMPTOMS": "symptoms", "PHYS_EXAM": "physical_examination", "FINDINGS": "initial_findings",
                  "SUSPECTED_DX": "suspected_condition", "TREATMENT_PLAN": "initial_treatment_plan"},
        "discharges": {"DISCH_ID": "discharge_id", "ADM_ID": "admission_id", "DISCH_MD": "discharging_physician_id",
                       "DISCH_DT": "discharge_datetime", "DISPOSITION": "discharge_destination", "DISCH_CONDITION": "condition_at_discharge",
                       "MEDS": "prescribed_medications", "FOLLOWUP_INSTR": "followup_instructions", "FOLLOWUP_APPT": "followup_appointments"},
    },
    "B": {
        "patients": {"patientId": "patient_id", "lastName": "last_name", "firstName": "first_name", "birthDate": "date_of_birth",
                     "sex": "gender", "address": "address", "phone": "phone_number", "emergencyContactName": "emergency_contact_name",
                     "emergencyContactPhone": "emergency_contact_phone", "vitalStatus": "life_status", "deathDate": "date_of_death"},
        "staff": {"staffId": "staff_id", "lastName": "last_name", "firstName": "first_name", "profession": "role"},
        "icd9": {"code": "icd9_code", "shortTitle": "short_description", "longTitle": "long_description"},
        "admissions": {"admissionId": "admission_id", "patientId": "patient_id", "admittedAt": "admission_datetime",
                       "admissionType": "admission_type", "admissionSource": "admission_source", "reason": "reason_for_visit",
                       "insurance": "insurance_info", "status": "admission_status", "currentCondition": "current_condition",
                       "admittingDoctorId": "admitting_professional_id"},
        "triage": {"triageId": "triage_id", "admissionId": "admission_id", "nurseId": "nurse_id", "assessedAt": "assessment_datetime",
                   "bloodPressure": "blood_pressure", "heartRate": "heart_rate", "respRate": "respiratory_rate",
                   "temperatureC": "body_temperature", "spo2": "oxygen_saturation", "painScore": "pain_level",
                   "symptoms": "reported_symptoms", "allergies": "known_allergies", "medications": "current_medications",
                   "mtsCategory": "triage_priority_level"},
        "unit_stays": {"stayId": "stay_id", "admissionId": "admission_id", "attendingId": "attending_staff_id", "unit": "unit_type",
                       "ward": "ward_name", "room": "room_number", "bed": "bed_number", "startAt": "entry_datetime",
                       "endAt": "exit_datetime", "transferReason": "transfer_reason"},
        "orders": {"orderId": "order_id", "admissionId": "admission_id", "orderedBy": "ordering_doctor_id", "orderedAt": "requested_date_time",
                   "indication": "reason_for_examination", "priority": "priority", "status": "order_status"},
        "exams": {"examId": "exam_id", "orderId": "order_id", "radiographerId": "technician_id", "performedAt": "examined_datetime",
                  "modality": "examination_type", "bodyRegion": "body_area", "status": "exam_status", "imageLink": "image_url",
                  "report": "report"},
        "procedures": {"surgeryId": "procedure_id", "admissionId": "admission_id", "procedure": "procedure_name", "performedAt": "procedure_date_time"},
        "diagnoses": {"diagnosisId": "diagnosis_id", "admissionId": "admission_id", "patientId": "patient_id", "icd9Code": "icd9_code",
                      "doctorId": "diagnosing_doctor_id", "diagnosedAt": "diagnosis_datetime", "rank": "diagnosis_type"},
        "notes": {"noteId": "note_id", "admissionId": "admission_id", "authorId": "author_staff_id", "noteType": "note_type",
                  "writtenAt": "creation_datetime", "text": "note_content", "plannedExams": "planned_examinations", "symptoms": "symptoms",
                  "physicalExam": "physical_examination", "findings": "initial_findings", "suspectedCondition": "suspected_condition",
                  "treatmentPlan": "initial_treatment_plan"},
        "discharges": {"dischargeId": "discharge_id", "admissionId": "admission_id", "physicianId": "discharging_physician_id",
                       "dischargedAt": "discharge_datetime", "destination": "discharge_destination", "condition": "condition_at_discharge",
                       "medications": "prescribed_medications", "followUpInstructions": "followup_instructions",
                       "followUpAppointments": "followup_appointments"},
    },
    "C": {
        "patients": {"@id": "patient_id", "name.family": "last_name", "name.given": "first_name", "birthDate": "date_of_birth",
                     "sex": "gender", "address": "address", "phone": "phone_number", "emergencyContact.name": "emergency_contact_name",
                     "emergencyContact.phone": "emergency_contact_phone", "status": "life_status", "deathTime": "date_of_death"},
        "staff": {"@id": "staff_id", "familyName": "last_name", "givenName": "first_name", "@role": "role"},
        "icd9": {"@code": "icd9_code", "short": "short_description", "long": "long_description"},
        "admissions": {"@id": "admission_id", "_parent": "patient_id", "admitTime": "admission_datetime", "type": "admission_type",
                       "route": "admission_source", "chiefComplaint": "reason_for_visit", "insurance": "insurance_info",
                       "state": "admission_status", "condition": "current_condition", "admittingDoctor@ref": "admitting_professional_id"},
        "triage": {"@id": "triage_id", "_parent": "admission_id", "@nurse": "nurse_id", "time": "assessment_datetime",
                   "vitals@bp": "blood_pressure", "vitals@hr": "heart_rate", "vitals@rr": "respiratory_rate",
                   "vitals@tempC": "body_temperature", "vitals@spo2": "oxygen_saturation", "pain": "pain_level",
                   "symptoms": "reported_symptoms", "allergies": "known_allergies", "medications": "current_medications",
                   "jtasLevel": "triage_priority_level"},
        "unit_stays": {"@id": "stay_id", "_parent": "admission_id", "@doctor": "attending_staff_id", "@unit": "unit_type",
                       "ward": "ward_name", "room": "room_number", "bed": "bed_number", "in": "entry_datetime", "out": "exit_datetime",
                       "reason": "transfer_reason"},
        "orders": {"@id": "order_id", "_parent": "admission_id", "@doctor": "ordering_doctor_id", "time": "requested_date_time",
                   "reason": "reason_for_examination", "priority": "priority", "status": "order_status"},
        "exams": {"@id": "exam_id", "_parent": "order_id", "@technician": "technician_id", "time": "examined_datetime",
                  "modality": "examination_type", "bodyPart": "body_area", "status": "exam_status", "image": "image_url", "report": "report"},
        "procedures": {"@id": "procedure_id", "_parent": "admission_id", "name": "procedure_name", "time": "procedure_date_time"},
        "diagnoses": {"@id": "diagnosis_id", "_parent": "admission_id", "@code": "icd9_code", "@role": "diagnosis_type",
                      "@doctor": "diagnosing_doctor_id", "time": "diagnosis_datetime"},
        "notes": {"@id": "note_id", "_parent": "admission_id", "@type": "note_type", "@author": "author_staff_id", "time": "creation_datetime",
                  "text": "note_content", "plannedExams": "planned_examinations", "symptoms": "symptoms", "physicalExam": "physical_examination",
                  "findings": "initial_findings", "suspected": "suspected_condition", "plan": "initial_treatment_plan"},
        "discharges": {"@id": "discharge_id", "_parent": "admission_id", "@doctor": "discharging_physician_id", "time": "discharge_datetime",
                       "destination": "discharge_destination", "condition": "condition_at_discharge", "medications": "prescribed_medications",
                       "instructions": "followup_instructions", "appointments": "followup_appointments"},
    },
    "D": {
        "patients": {"pid": "patient_id", "name.last": "last_name", "name.first": "first_name", "dob": "date_of_birth", "gender": "gender",
                     "contact.address": "address", "contact.phone": "phone_number", "next_of_kin.name": "emergency_contact_name",
                     "next_of_kin.phone": "emergency_contact_phone", "vital_status": "life_status", "deceased_at": "date_of_death"},
        "staff": {"id": "staff_id", "surname": "last_name", "given_name": "first_name", "cadre": "role"},
        "icd9": {"code": "icd9_code", "title_short": "short_description", "title_long": "long_description"},
        "admissions": {"encounter_id": "admission_id", "_parent": "patient_id", "admitted_at": "admission_datetime",
                       "encounter_type": "admission_type", "referral_source": "admission_source", "presenting_complaint": "reason_for_visit",
                       "payer": "insurance_info", "encounter_status": "admission_status", "condition": "current_condition",
                       "admitted_by": "admitting_professional_id"},
        "triage": {"triage_id": "triage_id", "_parent": "admission_id", "nurse": "nurse_id", "assessed_at": "assessment_datetime",
                   "vitals.bp": "blood_pressure", "vitals.pulse": "heart_rate", "vitals.resp_rate": "respiratory_rate",
                   "vitals.temperature.value": "body_temperature", "vitals.temperature.unit": "temperature_unit",
                   "vitals.spo2": "oxygen_saturation", "pain_score": "pain_level", "symptoms": "reported_symptoms",
                   "allergies": "known_allergies", "medications": "current_medications", "sats_colour": "triage_priority_level"},
        "unit_stays": {"movement_id": "stay_id", "_parent": "admission_id", "clinician": "attending_staff_id", "unit": "unit_type",
                       "ward": "ward_name", "room": "room_number", "bed": "bed_number", "from": "entry_datetime", "to": "exit_datetime",
                       "reason": "transfer_reason"},
        "orders": {"request_id": "order_id", "_parent": "admission_id", "requested_by": "ordering_doctor_id",
                   "requested_at": "requested_date_time", "indication": "reason_for_examination", "urgency": "priority", "state": "order_status"},
        "exams": {"study_id": "exam_id", "_parent": "order_id", "radiographer": "technician_id", "performed_at": "examined_datetime",
                  "modality": "examination_type", "region": "body_area", "status": "exam_status", "image_uri": "image_url", "findings": "report"},
        "procedures": {"op_id": "procedure_id", "_parent": "admission_id", "name": "procedure_name", "performed_at": "procedure_date_time"},
        "diagnoses": {"dx_id": "diagnosis_id", "_parent": "admission_id", "icd9": "icd9_code", "clinician": "diagnosing_doctor_id",
                      "recorded_at": "diagnosis_datetime", "is_primary": "diagnosis_type"},
        "notes": {"note_id": "note_id", "_parent": "admission_id", "author": "author_staff_id", "category": "note_type",
                  "written_at": "creation_datetime", "body": "note_content", "plan_exams": "planned_examinations", "symptoms": "symptoms",
                  "exam": "physical_examination", "findings": "initial_findings", "impression": "suspected_condition",
                  "plan": "initial_treatment_plan"},
        "discharges": {"discharge_id": "discharge_id", "_parent": "admission_id", "clinician": "discharging_physician_id",
                       "discharged_at": "discharge_datetime", "destination": "discharge_destination", "condition": "condition_at_discharge",
                       "medications": "prescribed_medications", "instructions": "followup_instructions", "appointments": "followup_appointments"},
    },
}

# --------------------------------------------------------------------------- label maps
# Per source: canonical field -> {source label (matched case/whitespace-insensitively): common value}
_COMMON = {
    "admission_type": ["Emergency", "Urgent", "Elective", "Outpatient", "Newborn"],
    "admission_status": ["Active", "Completed"],
    "current_condition": ["Good", "Fair", "Serious", "Critical"],
    "triage_priority_level": ["Critical", "High", "Medium", "Low", "Non-urgent"],
    "unit_type": ["ED", "CCU", "ICU", "General Ward"],
    "priority": ["Routine", "Urgent", "STAT"],
    "order_status": ["Ordered", "Completed", "Cancelled"],
    "examination_type": ["X-Ray", "CT", "MRI", "Ultrasound"],
    "exam_status": ["Completed", "Preliminary"],
    "note_type": ["Emergency Assessment", "Progress Note", "Discharge Summary"],
    "discharge_destination": ["Home", "Home Health Care", "Rehabilitation", "Skilled Nursing Facility",
                              "Transfer to Other Hospital", "Against Medical Advice", "Expired"],
    "gender": ["Male", "Female", "Other"],
    "life_status": ["Alive", "Deceased"],
    "role": ["Physician", "Nurse", "Surgeon", "Radiology Technician"],
}


def _zip(field, labels):
    return dict(zip(labels, _COMMON[field]))


LABEL_MAP = {
    "A": {
        "admission_type": _zip("admission_type", ["EMERGENCY", "URGENT", "ELECTIVE", "OUTPATIENT", "NEWBORN"]),
        "admission_status": _zip("admission_status", ["IN HOUSE", "DISCHARGED"]),
        "current_condition": _zip("current_condition", ["GOOD", "FAIR", "SERIOUS", "CRITICAL"]),
        "triage_priority_level": _zip("triage_priority_level", ["1", "2", "3", "4", "5"]),          # CTAS
        "unit_type": _zip("unit_type", ["ED", "CCU", "ICU", "WARD"]),
        "priority": _zip("priority", ["ROUTINE", "URGENT", "STAT"]),
        "order_status": _zip("order_status", ["ORDERED", "DONE", "CANCELLED"]),
        "examination_type": _zip("examination_type", ["XR", "CT", "MR", "US"]),
        "exam_status": _zip("exam_status", ["FINAL", "PRELIM"]),
        "note_type": _zip("note_type", ["ED ASSESSMENT", "PROGRESS", "DISCHARGE SUMMARY"]),
        "discharge_destination": _zip("discharge_destination", ["HOME", "HOME HEALTH", "REHAB", "SNF", "TRANSFER", "AMA", "EXPIRED"]),
        "gender": _zip("gender", ["M", "F", "X"]),
        "life_status": _zip("life_status", ["ALIVE", "DECEASED"]),
        "role": _zip("role", ["MD", "RN", "SURG", "RAD TECH"]),
    },
    "B": {
        "admission_type": _zip("admission_type", ["Emergency", "Urgent", "Planned", "Day case", "Newborn"]),
        "admission_status": _zip("admission_status", ["open", "closed"]),
        "current_condition": _zip("current_condition", ["good", "fair", "serious", "critical"]),
        "triage_priority_level": _zip("triage_priority_level", ["Red", "Orange", "Yellow", "Green", "Blue"]),  # Manchester
        "unit_type": _zip("unit_type", ["A&E", "Coronary Care", "Intensive Care", "General Ward"]),
        "priority": _zip("priority", ["routine", "urgent", "immediate"]),
        "order_status": _zip("order_status", ["requested", "reported", "cancelled"]),
        "examination_type": _zip("examination_type", ["X-ray", "CT", "MRI", "Ultrasound"]),
        "exam_status": _zip("exam_status", ["final", "preliminary"]),
        "note_type": _zip("note_type", ["Emergency assessment", "Progress", "Discharge letter"]),
        "discharge_destination": _zip("discharge_destination", ["Home", "Home care", "Rehabilitation", "Nursing home",
                                                                "Other hospital", "Left against advice", "Deceased"]),
        "gender": _zip("gender", ["male", "female", "diverse"]),
        "life_status": _zip("life_status", ["alive", "deceased"]),
        "role": _zip("role", ["Doctor", "Nurse", "Surgeon", "Radiographer"]),
    },
    "C": {
        "admission_type": _zip("admission_type", ["ER", "URG", "SCHED", "OPD", "NB"]),
        "admission_status": _zip("admission_status", ["ONGOING", "COMPLETED"]),
        "current_condition": _zip("current_condition", ["GOOD", "FAIR", "SERIOUS", "CRITICAL"]),
        "triage_priority_level": _zip("triage_priority_level", ["Level 1", "Level 2", "Level 3", "Level 4", "Level 5"]),  # JTAS
        "unit_type": {"ER": "ED", "CCU": "CCU", "ICU": "ICU", "MICU": "ICU", "SICU": "ICU", "GW": "General Ward"},
        "priority": _zip("priority", ["ROUTINE", "URGENT", "STAT"]),
        "order_status": _zip("order_status", ["ORDERED", "COMPLETED", "CANCELLED"]),
        "examination_type": _zip("examination_type", ["XR", "CT", "MRI", "US"]),
        "exam_status": _zip("exam_status", ["FINAL", "PRELIMINARY"]),
        "note_type": _zip("note_type", ["ER_ASSESSMENT", "PROGRESS", "DISCHARGE_SUMMARY"]),
        "discharge_destination": _zip("discharge_destination", ["HOME", "HOME_CARE", "REHAB", "NURSING_FACILITY", "TRANSFER", "AMA", "DEATH"]),
        "gender": _zip("gender", ["M", "F", "O"]),
        "life_status": _zip("life_status", ["LIVING", "DECEASED"]),
        "role": _zip("role", ["DOCTOR", "NURSE", "SURGEON", "RADIOLOGIC_TECH"]),
    },
    "D": {
        "admission_type": _zip("admission_type", ["emergency", "urgent", "elective", "ambulatory", "neonatal"]),
        "admission_status": _zip("admission_status", ["in_progress", "discharged"]),
        "current_condition": _zip("current_condition", ["good", "fair", "serious", "critical"]),
        "triage_priority_level": _zip("triage_priority_level", ["red", "orange", "yellow", "green", "blue"]),  # SATS
        "unit_type": _zip("unit_type", ["casualty", "ccu", "icu", "ward"]),
        "priority": _zip("priority", ["routine", "urgent", "stat"]),
        "order_status": _zip("order_status", ["requested", "completed", "cancelled"]),
        "examination_type": _zip("examination_type", ["x-ray", "ct", "mri", "ultrasound"]),
        "exam_status": _zip("exam_status", ["final", "provisional"]),
        "note_type": _zip("note_type", ["admission_note", "ward_round", "discharge_summary"]),
        "discharge_destination": _zip("discharge_destination", ["home", "home_based_care", "rehabilitation", "step_down_facility",
                                                                "transfer", "refused_treatment", "died"]),
        "gender": _zip("gender", ["male", "female", "other"]),
        "life_status": _zip("life_status", ["alive", "deceased"]),
        "role": _zip("role", ["medical_officer", "nurse", "surgeon", "radiographer"]),
    },
}

# Diagnosis rank encodings (Primary vs Secondary) differ per source.
DIAGNOSIS_RANK = {
    "A": lambda v: "Primary" if str(v).strip() == "1" else ("Secondary" if str(v).strip().isdigit() else None),
    "B": lambda v: {"principal": "Primary", "secondary": "Secondary"}.get(str(v).strip().lower()),
    "C": lambda v: {"main": "Primary", "sub": "Secondary"}.get(str(v).strip().lower()),
    "D": lambda v: {True: "Primary", False: "Secondary", "true": "Primary", "false": "Secondary"}.get(
        v if isinstance(v, bool) else str(v).strip().lower()),
}

# Unit of the temperature field when the source does not state it per record.
TEMPERATURE_UNIT = {"A": "F", "B": "C", "C": "C", "D": None}   # D states the unit in each record

# Physiologic plausibility ranges (values outside are set to NULL and logged).
NUMERIC_RANGES = {"heart_rate": (20, 250), "respiratory_rate": (4, 60), "oxygen_saturation": (50, 100),
                  "pain_level": (0, 10), "body_temperature": (30.0, 45.0)}

# Required (NOT NULL) common fields per entity. Missing -> record rejected.
REQUIRED = {
    "patients": ["patient_id", "first_name", "last_name", "date_of_birth"],
    "staff": ["staff_id", "first_name", "last_name", "role"],
    "icd9": ["icd9_code"],
    "admissions": ["admission_id", "patient_id", "admission_datetime", "admission_type"],
    "discharges": ["discharge_id", "admission_id", "discharging_physician_id", "discharge_datetime", "discharge_destination"],
    "triage": ["triage_id", "admission_id", "nurse_id", "assessment_datetime", "triage_priority_level"],
    "unit_stays": ["stay_id", "admission_id", "attending_staff_id", "unit_type", "entry_datetime"],
    "orders": ["order_id", "admission_id", "ordering_doctor_id", "requested_date_time"],
    "exams": ["exam_id", "order_id", "technician_id", "examined_datetime", "examination_type"],
    "procedures": ["procedure_id", "admission_id", "procedure_name", "procedure_date_time"],
    "diagnoses": ["diagnosis_id", "admission_id", "icd9_code", "diagnosing_doctor_id", "diagnosis_datetime", "diagnosis_type"],
    "notes": ["note_id", "admission_id", "author_staff_id", "note_type", "creation_datetime"],
}

# Field kinds used by the standardizer.
TIMESTAMP_FIELDS = {"date_of_death", "admission_datetime", "discharge_datetime", "assessment_datetime", "entry_datetime",
                    "exit_datetime", "requested_date_time", "examined_datetime", "procedure_date_time", "diagnosis_datetime",
                    "creation_datetime"}
DATE_FIELDS = {"date_of_birth"}
ID_FIELDS = {"patient_id", "staff_id", "admission_id", "discharge_id", "triage_id", "stay_id", "order_id", "exam_id",
             "procedure_id", "diagnosis_id", "note_id", "nurse_id", "attending_staff_id", "ordering_doctor_id", "technician_id",
             "diagnosing_doctor_id", "author_staff_id", "discharging_physician_id", "admitting_professional_id"}
STAFF_REFS = {"nurse_id", "attending_staff_id", "ordering_doctor_id", "technician_id", "diagnosing_doctor_id",
              "author_staff_id", "discharging_physician_id", "admitting_professional_id"}
NAME_FIELDS = {"first_name", "last_name", "emergency_contact_name"}
