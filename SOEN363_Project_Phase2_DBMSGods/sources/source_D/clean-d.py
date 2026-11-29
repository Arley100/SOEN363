# %% [markdown]
"""
# continent-d.json import script cleaner to sql files.

This script imports, cleans and creates insert sql scripts for the continent-d.json data
"""


# %% [markdown]

"""
# Import the data
"""

# %%

import json

from pydantic import BaseModel, ValidationError

from d_types import (
    Admission,
    ClinicalNote,
    ContinentDRecords,
    Diagnosis,
    DiagnosticExamination,
    DiagnosticOrder,
    Discharge,
    ICD9Dictionary,
    Patient,
    RadiologyExamination,
    Staff,
    SurgicalProcedure,
    TriageAssessment,
    UnitStay,
)

with open("continent-d.json", "r") as file:
    json_data = json.load(file)

# %% [markdown]
"""
# Create a type parser for all the types.

The types define the minimum validity of a record to be considered to be imported in the new
database system.

If the record type doens't match it will be discarded.

Here are the type assumptions:
    1. Any record with a missing id will be discarded since it cannot be mapped back to a value of the old record
    2. Date time fields need to be in a valid format or the record will be discarded.
    3. ICD-9 Codes must be in the format XXX.X or will be discarded.

Records have little assumptions but some records have sensible defaults for when values matter less.

They are:
    1. When gender is missing it is set as an "undefined" gender type
    2. When admission_type is missing, it is set as "Elective"
    3. If the pain level isn't between 0 and 10 it is set to null
"""

# %%


def parse_types[T: BaseModel](
    records: list, record_type: type[T]
) -> tuple[list[T], list]:
    parsed: list[T] = []
    invalid_records = []
    for record in records:
        try:
            parsed_record = record_type.model_validate(record, by_name=True)
            parsed.append(parsed_record)
        except ValidationError:
            invalid_records.append(record)
            continue

    return parsed, invalid_records


def parse_all_records(json_data) -> ContinentDRecords:
    print("parsing all records for type validation")
    print(f"patients before: {len(json_data['patients'])}")
    patients, invalid_patients = parse_types(json_data["patients"], Patient)
    print(f"patients after: invalid {len(invalid_patients)}, valid {len(patients)}")
    print(f"staff before: {len(json_data['staff'])}")
    staff, invalid_staff = parse_types(json_data["staff"], Staff)
    print(f"staff after: invalid {len(invalid_staff)}, valid {len(staff)}")
    print(f"icd9_dictionary before: {len(json_data['icd9_dictionary'])}")
    icd9_dictionary, invalid_icd9_dictionary = parse_types(
        json_data["icd9_dictionary"], ICD9Dictionary
    )
    print(
        f"icd9_dictionary after: invalid {len(invalid_icd9_dictionary)}, valid {len(icd9_dictionary)}"
    )
    print(f"admissions before: {len(json_data['admissions'])}")
    admissions, invalid_admissions = parse_types(json_data["admissions"], Admission)
    print(
        f"admissions after: invalid {len(invalid_admissions)}, valid {len(admissions)}"
    )
    print(f"triage_assessments before: {len(json_data['triage_assessments'])}")
    triage_assessments, invalid_triage_assessments = parse_types(
        json_data["triage_assessments"], TriageAssessment
    )
    print(
        f"triage_assessments after: invalid {len(invalid_triage_assessments)}, valid {len(triage_assessments)}"
    )
    print(f"unit_stays before: {len(json_data['unit_stays'])}")
    unit_stays, invalid_unit_stays = parse_types(json_data["unit_stays"], UnitStay)
    print(
        f"unit_stays after: invalid {len(invalid_unit_stays)}, valid {len(unit_stays)}"
    )
    print(
        f"diagnostic_examinations before: {len(json_data['diagnostic_examinations'])}"
    )
    diagnostic_examinations, invalid_diagnostic_examinations = parse_types(
        json_data["diagnostic_examinations"], DiagnosticExamination
    )
    print(
        f"diagnostic_examinations after: invalid {len(invalid_diagnostic_examinations)}, valid {len(diagnostic_examinations)}"
    )
    print(f"diagnostic_orders before: {len(json_data['diagnostic_orders'])}")
    diagnostic_orders, invalid_diagnostic_orders = parse_types(
        json_data["diagnostic_orders"], DiagnosticOrder
    )
    print(
        f"diagnostic_orders after: invalid {len(invalid_diagnostic_orders)}, valid {len(diagnostic_orders)}"
    )
    print(f"radiology_examinations before: {len(json_data['radiology_examinations'])}")
    radiology_examinations, invalid_radiology_examinations = parse_types(
        json_data["radiology_examinations"], RadiologyExamination
    )
    print(
        f"radiology_examinations after: invalid {len(invalid_radiology_examinations)}, valid {len(radiology_examinations)}"
    )
    print(f"surgical_procedures before: {len(json_data['surgical_procedures'])}")
    surgical_procedures, invalid_surgical_procedures = parse_types(
        json_data["surgical_procedures"], SurgicalProcedure
    )
    print(
        f"surgical_procedures after: invalid {len(invalid_surgical_procedures)}, valid {len(surgical_procedures)}"
    )
    print(f"diagnoses before: {len(json_data['diagnoses'])}")
    diagnoses, invalid_diagnoses = parse_types(json_data["diagnoses"], Diagnosis)
    print(f"diagnoses after: invalid {len(invalid_diagnoses)}, valid {len(diagnoses)}")
    print(f"clinical_notes before: {len(json_data['clinical_notes'])}")
    clinical_notes, invalid_clinical_notes = parse_types(
        json_data["clinical_notes"], ClinicalNote
    )
    print(
        f"clinical_notes after: invalid {len(invalid_clinical_notes)}, valid {len(clinical_notes)}"
    )
    print(f"discharge_records before: {len(json_data['discharge_records'])}")
    discharge_records, invalid_discharge_records = parse_types(
        json_data["discharge_records"], Discharge
    )
    print(
        f"discharge_records after: invalid {len(invalid_discharge_records)}, valid {len(discharge_records)}"
    )

    return ContinentDRecords(
        patients=patients,
        staff=staff,
        icd9_dictionary=icd9_dictionary,
        admissions=admissions,
        triage_assessments=triage_assessments,
        unit_stays=unit_stays,
        diagnostic_examinations=diagnostic_examinations,
        diagnostic_orders=diagnostic_orders,
        radiology_examinations=radiology_examinations,
        surgical_procedures=surgical_procedures,
        diagnoses=diagnoses,
        clinical_notes=clinical_notes,
        discharge_records=discharge_records,
    )


parsed_records = parse_all_records(json_data)
# %% [markdown]
"""
# Converting to dataframes and verifying the consitency of the data
"""

# %%
import pandas as pd

patients = pd.DataFrame([r.model_dump() for r in parsed_records.patients])
staff = pd.DataFrame([r.model_dump() for r in parsed_records.staff])
icd9_dictionary = pd.DataFrame([r.model_dump() for r in parsed_records.icd9_dictionary])
admissions = pd.DataFrame([r.model_dump() for r in parsed_records.admissions])
triage_assessments = pd.DataFrame(
    [r.model_dump() for r in parsed_records.triage_assessments]
)
unit_stays = pd.DataFrame([r.model_dump() for r in parsed_records.unit_stays])
diagnostic_examinations = pd.DataFrame(
    [r.model_dump() for r in parsed_records.diagnostic_examinations]
)
diagnostic_orders = pd.DataFrame(
    [r.model_dump() for r in parsed_records.diagnostic_orders]
)
radiology_examinations = pd.DataFrame(
    [r.model_dump() for r in parsed_records.radiology_examinations]
)
surgical_procedures = pd.DataFrame(
    [r.model_dump() for r in parsed_records.surgical_procedures]
)
diagnoses = pd.DataFrame([r.model_dump() for r in parsed_records.diagnoses])
clinical_notes = pd.DataFrame([r.model_dump() for r in parsed_records.clinical_notes])
discharge_records = pd.DataFrame(
    [r.model_dump() for r in parsed_records.discharge_records]
)


def keep_valid_foreign_keys(records, foreign_key, parent, parent_key, relationship):
    before = len(records)
    records = records[records[foreign_key].isin(parent[parent_key])]
    print(f"{relationship}: {before} before, {len(records)} after")
    return records


def remove_duplicate_keys(record, primary_key: str, relationship: str):
    before = len(record)
    after = record.drop_duplicates(subset=[primary_key])
    print(
        f"Removing duplicate keys from {relationship}. Before: {before}, after: {len(after)}"
    )
    return after


def remove_foreign_invalid_keys():
    global admissions
    global triage_assessments
    global unit_stays
    global diagnostic_examinations
    global diagnostic_orders
    global radiology_examinations
    global surgical_procedures
    global diagnoses
    global clinical_notes
    global discharge_records
    print("removing foreign keys")
    admissions = keep_valid_foreign_keys(
        admissions, "patient_id", patients, "patient_id", "Admissions -> patients"
    )
    admissions = keep_valid_foreign_keys(
        admissions,
        "admitting_professional_id",
        staff,
        "staff_id",
        "Admissions -> admitting staff",
    )

    triage_assessments = keep_valid_foreign_keys(
        triage_assessments,
        "admission_id",
        admissions,
        "admission_id",
        "Triage -> admissions",
    )
    triage_assessments = keep_valid_foreign_keys(
        triage_assessments, "nurse_id", staff, "staff_id", "Triage -> staff"
    )

    unit_stays = keep_valid_foreign_keys(
        unit_stays,
        "admission_id",
        admissions,
        "admission_id",
        "Unit stays -> admissions",
    )
    unit_stays = keep_valid_foreign_keys(
        unit_stays, "attending_staff_id", staff, "staff_id", "Unit stays -> staff"
    )

    diagnostic_orders = keep_valid_foreign_keys(
        diagnostic_orders,
        "admission_id",
        admissions,
        "admission_id",
        "Diagnostic orders -> admissions",
    )
    diagnostic_orders = keep_valid_foreign_keys(
        diagnostic_orders,
        "ordering_doctor_id",
        staff,
        "staff_id",
        "Diagnostic orders -> staff",
    )

    diagnostic_examinations = keep_valid_foreign_keys(
        diagnostic_examinations,
        "order_id",
        diagnostic_orders,
        "order_id",
        "Diagnostic examinations -> orders",
    )
    radiology_examinations = keep_valid_foreign_keys(
        radiology_examinations,
        "exam_id",
        diagnostic_examinations,
        "examination_id",
        "Radiology examinations -> diagnostic examinations",
    )
    radiology_examinations = keep_valid_foreign_keys(
        radiology_examinations,
        "technician_id",
        staff,
        "staff_id",
        "Radiology examinations -> staff",
    )

    surgical_procedures = keep_valid_foreign_keys(
        surgical_procedures,
        "admission_id",
        admissions,
        "admission_id",
        "Surgical procedures -> admissions",
    )

    diagnoses = keep_valid_foreign_keys(
        diagnoses, "admission_id", admissions, "admission_id", "Diagnoses -> admissions"
    )
    diagnoses = keep_valid_foreign_keys(
        diagnoses,
        "icd9_code",
        icd9_dictionary,
        "icd9_code",
        "Diagnoses -> ICD-9 dictionary",
    )
    diagnoses = keep_valid_foreign_keys(
        diagnoses,
        "diagnosing_doctor_id",
        staff,
        "staff_id",
        "Diagnoses -> staff",
    )

    clinical_notes = keep_valid_foreign_keys(
        clinical_notes,
        "admission_id",
        admissions,
        "admission_id",
        "Clinical notes -> admissions",
    )
    clinical_notes = keep_valid_foreign_keys(
        clinical_notes,
        "author_staff_id",
        staff,
        "staff_id",
        "Clinical notes -> staff",
    )

    discharge_records = keep_valid_foreign_keys(
        discharge_records,
        "admission_id",
        admissions,
        "admission_id",
        "Discharge records -> admissions",
    )
    discharge_records = keep_valid_foreign_keys(
        discharge_records,
        "discharging_physician_id",
        staff,
        "staff_id",
        "Discharge records -> staff",
    )


# Removing duplicates

patients = remove_duplicate_keys(patients, "patient_id", "patients")
staff = remove_duplicate_keys(staff, "staff_id", "staff")
icd9_dictionary = remove_duplicate_keys(icd9_dictionary, "icd9_code", "icd9_dictionary")
admissions = remove_duplicate_keys(admissions, "admission_id", "admissions")
triage_assessments = remove_duplicate_keys(
    triage_assessments, "triage_id", "triage_assessments"
)
unit_stays = remove_duplicate_keys(unit_stays, "stay_id", "unit_stays")
diagnostic_examinations = remove_duplicate_keys(
    diagnostic_examinations, "examination_id", "diagnostic_examinations"
)
diagnostic_orders = remove_duplicate_keys(
    diagnostic_orders, "order_id", "diagnostic_orders"
)
radiology_examinations = remove_duplicate_keys(
    radiology_examinations, "exam_id", "radiology_examinations"
)
surgical_procedures = remove_duplicate_keys(
    surgical_procedures, "procedure_id", "surgical_procedures"
)
diagnoses = remove_duplicate_keys(diagnoses, "diagnosis_id", "diagnoses")
clinical_notes = remove_duplicate_keys(clinical_notes, "note_id", "clinical_notes")
discharge_records = remove_duplicate_keys(
    discharge_records, "discharge_id", "discharge_records"
)


remove_foreign_invalid_keys()


# %% [markdown]
"""
# Validate that the chronological realtionships are held
"""


# %%
def keep_after_related_time(
    records,
    records_fk: str,
    record_date_time: str,
    related,
    related_key: str,
    related_date_time: str,
    relationship: str,
):
    joined = records[[records_fk, record_date_time]].merge(
        related[[related_key, related_date_time]],
        how="left",
        left_on=records_fk,
        right_on=related_key,
    )
    valid_rows = pd.to_datetime(joined[record_date_time]) >= pd.to_datetime(
        joined[related_date_time]
    )
    joined = joined[valid_rows]
    before = len(records)
    after = records[records[records_fk].isin(joined[records_fk])]
    print(f"{relationship} before: {before}, after: {len(after)}")
    return after

def keep_before_related_time(
    records,
    records_fk: str,
    record_date_time: str,
    related,
    related_key: str,
    related_date_time: str,
    relationship: str,
):
    joined = records[[records_fk, record_date_time]].merge(
        related[[related_key, related_date_time]],
        how="left",
        left_on=records_fk,
        right_on=related_key,
    )
    valid_rows = pd.to_datetime(joined[record_date_time]) <= pd.to_datetime(
        joined[related_date_time]
    )
    joined = joined[valid_rows]
    before = len(records)
    after = records[records[records_fk].isin(joined[records_fk])]
    print(f"{relationship} before: {before}, after: {len(after)}")
    return after


triage_assessments = keep_after_related_time(
    triage_assessments,
    "admission_id",
    "assessment_datetime",
    admissions,
    "admission_id",
    "admission_datetime",
    "The triage must be done after a patient is admitted",
)
unit_stays = keep_after_related_time(
    unit_stays,
    "admission_id",
    "entry_datetime",
    admissions,
    "admission_id",
    "admission_datetime",
    "unit_stays entry must come admissions entry",
)

diagnoses = keep_after_related_time(
    diagnoses,
    "admission_id",
    "diagnosis_datetime",
    admissions,
    "admission_id",
    "admission_datetime",
    "diagnoses time must come admissions entry",
)
diagnostic_orders = keep_after_related_time(
    diagnostic_orders,
    "admission_id",
    "requested_date_time",
    admissions,
    "admission_id",
    "admission_datetime",
    "diagnostic order time must come after admissions entry",
)
surgical_procedures = keep_after_related_time(
    surgical_procedures,
    "admission_id",
    "procedure_date_time",
    admissions,
    "admission_id",
    "admission_datetime",
    "surgical procedure time must come after admissions entry",
)
clinical_notes = keep_after_related_time(
    clinical_notes,
    "admission_id",
    "creation_datetime",
    admissions,
    "admission_id",
    "admission_datetime",
    "clinical note creation time must come after admissions entry",
)

discharge_records = keep_after_related_time(
    discharge_records,
    "admission_id",
    "discharge_datetime",
    admissions,
    "admission_id",
    "admission_datetime",
    "discharge time must come after admissions entry",
)

admissions = keep_before_related_time(
    admissions,
    "admission_id",
    "admission_datetime",
    discharge_records,
    "admission_id",
    "discharge_datetime",
    "admissions must come before discharge"
)

remove_foreign_invalid_keys()

# %% [markdown]
"""
# Create insert script into the db
"""

# %%

continent_id = 4
integrated_id_offset = 40_000


def format_sql_value(val):
    if val is None:
        return "NULL"
    elif isinstance(val, bool):
        return "TRUE" if val else "FALSE"
    elif isinstance(val, (int, float)):
        return str(val)
    else:
        return f"'{val!s}'"


def base_model_to_insert_row(instance: BaseModel) -> str:
    field_values: list = []
    for _, field_value in instance:
        field_values.append(field_value)

    return f"({', '.join(format_sql_value(v) for v in field_values)})"


def add_offset_to_key(records, key: str):
    records[key] += integrated_id_offset
    return records


def create_insert_statement[T: BaseModel](
    records, id_key: str, cls: type[T], table_name: str
) -> str:
    field_names: list[str] = list(cls.model_fields.keys())
    formatted_names = ", ".join(field_names)
    formatted_values = ",\n".join(
        base_model_to_insert_row(cls.model_construct(**pd_row))
        for i, pd_row in enumerate(records.to_dict(orient="records"))
    )

    formatted_identifier_mapping = ",\n".join(
        f"('{table_name}', {continent_id}, {pd_row[id_key]}, {pd_row[id_key] - integrated_id_offset})"
        for pd_row in records.to_dict(orient="records")
    )

    return f"""INSERT INTO {table_name} ({formatted_names}) VALUES
{formatted_values}
;

INSERT INTO IdentifierMap (entity_type, source_system_id, source_local_id, integrated_id) VALUES
{formatted_identifier_mapping}
;
"""


def create_insert_statement_without_conflict[T: BaseModel](
    records, id_key: str, cls: type[T], table_name: str
) -> str:
    field_names: list[str] = list(cls.model_fields.keys())
    formatted_names = ", ".join(field_names)
    formatted_values = ",\n".join(
        base_model_to_insert_row(cls.model_construct(**pd_row))
        for pd_row in records.to_dict(orient="records")
    )

    return f"""INSERT INTO {table_name} ({formatted_names}) VALUES
{formatted_values}

ON CONFLICT ({id_key}) DO NOTHING;
"""


print(
    f"Off setting all the primary and fk by {integrated_id_offset} before creating statements"
)
patients = add_offset_to_key(patients, "patient_id")
staff = add_offset_to_key(staff, "staff_id")
admissions = add_offset_to_key(admissions, "admission_id")
admissions = add_offset_to_key(admissions, "patient_id")
admissions = add_offset_to_key(admissions, "admitting_professional_id")
triage_assessments = add_offset_to_key(triage_assessments, "triage_id")
triage_assessments = add_offset_to_key(triage_assessments, "admission_id")
triage_assessments = add_offset_to_key(triage_assessments, "nurse_id")
unit_stays = add_offset_to_key(unit_stays, "stay_id")
unit_stays = add_offset_to_key(unit_stays, "admission_id")
unit_stays = add_offset_to_key(unit_stays, "attending_staff_id")
diagnostic_examinations = add_offset_to_key(diagnostic_examinations, "examination_id")
diagnostic_examinations = add_offset_to_key(diagnostic_examinations, "order_id")
diagnostic_orders = add_offset_to_key(diagnostic_orders, "order_id")
diagnostic_orders = add_offset_to_key(diagnostic_orders, "admission_id")
diagnostic_orders = add_offset_to_key(diagnostic_orders, "ordering_doctor_id")
radiology_examinations = add_offset_to_key(radiology_examinations, "exam_id")
radiology_examinations = add_offset_to_key(radiology_examinations, "technician_id")
surgical_procedures = add_offset_to_key(surgical_procedures, "procedure_id")
surgical_procedures = add_offset_to_key(surgical_procedures, "admission_id")
diagnoses = add_offset_to_key(diagnoses, "diagnosis_id")
diagnoses = add_offset_to_key(diagnoses, "admission_id")
diagnoses = add_offset_to_key(diagnoses, "diagnosing_doctor_id")
clinical_notes = add_offset_to_key(clinical_notes, "note_id")
clinical_notes = add_offset_to_key(clinical_notes, "admission_id")
clinical_notes = add_offset_to_key(clinical_notes, "author_staff_id")
discharge_records = add_offset_to_key(discharge_records, "discharge_id")
discharge_records = add_offset_to_key(discharge_records, "admission_id")
discharge_records = add_offset_to_key(discharge_records, "discharging_physician_id")

patients_insert_statement = create_insert_statement(
    patients, "patient_id", Patient, "Patients"
)
staff_insert_statement = create_insert_statement(staff, "staff_id", Staff, "Staff")
icd9_dictionary_insert_statement = create_insert_statement_without_conflict(
    icd9_dictionary, "icd9_code", ICD9Dictionary, "ICD9_Dictionary"
)
admissions_insert_statement = create_insert_statement(
    admissions, "admission_id", Admission, "Admission"
)
triage_assessments_insert_statement = create_insert_statement(
    triage_assessments, "triage_id", TriageAssessment, "TriageAssessments"
)
unit_stays_insert_statement = create_insert_statement(
    unit_stays, "stay_id", UnitStay, "UnitStays"
)
diagnostic_examinations_insert_statement = create_insert_statement(
    diagnostic_examinations,
    "examination_id",
    DiagnosticExamination,
    "DiagnosticExamination",
)
diagnostic_orders_insert_statement = create_insert_statement(
    diagnostic_orders, "order_id", DiagnosticOrder, "DiagnosticOrder"
)
radiology_examinations_insert_statement = create_insert_statement(
    radiology_examinations, "exam_id", RadiologyExamination, "RadiologyExamination"
)
surgical_procedures_insert_statement = create_insert_statement(
    surgical_procedures, "procedure_id", SurgicalProcedure, "SurgicalProcedures"
)
diagnoses_insert_statement = create_insert_statement(
    diagnoses, "diagnosis_id", Diagnosis, "Diagnosis"
)
clinical_notes_insert_statement = create_insert_statement(
    clinical_notes, "note_id", ClinicalNote, "ClinicalNote"
)
discharge_records_insert_statement = create_insert_statement(
    discharge_records, "discharge_id", Discharge, "DischargeRecords"
)


with open("populate_d.sql", "w") as file:
    file.write(f"""INSERT INTO SourceSystem (source_system_id, source_code, continent, file_format) VALUES
({continent_id}, 'D', 'South America', 'JSON');
""")
    file.write(patients_insert_statement)
    file.write(staff_insert_statement)
    file.write(icd9_dictionary_insert_statement)
    file.write(admissions_insert_statement)
    file.write(triage_assessments_insert_statement)
    file.write(unit_stays_insert_statement)
    file.write(diagnostic_orders_insert_statement)
    file.write(diagnostic_examinations_insert_statement)
    file.write(radiology_examinations_insert_statement)
    file.write(surgical_procedures_insert_statement)
    file.write(diagnoses_insert_statement)
    file.write(clinical_notes_insert_statement)
    file.write(discharge_records_insert_statement)
