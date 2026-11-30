from pathlib import Path
import json
import os
import sqlite3
import pandas as pd

# Find the project folder from this script's location
PROJECT_FOLDER = Path(__file__).resolve().parents[1]

# Look up integrated identifiers
def read_ids(connection, source_id, entity_type):
    # Read the original and integrated IDs for one parent entity
    rows = connection.execute("""
        SELECT source_local_id, integrated_id
        FROM IdentifierMap
        WHERE source_system_id = ? AND entity_type = ?;
    """, (source_id, entity_type))
    identifiers = {}
    # Build the lookup used by pandas map when replacing foreign keys
    for local_id, integrated_id in rows:
        identifiers[local_id] = int(integrated_id)
    return identifiers

# Save source identifier mappings
def save_mapping(connection, source_id, entity_type, local_id, integrated_id, method):
    # Keep the source identifier beside the ID assigned in the shared database
    connection.execute("""
        INSERT INTO IdentifierMap (
            entity_type, source_system_id, source_local_id,
            integrated_id, match_method
        )
        VALUES (?, ?, ?, ?, ?);
    """, (entity_type, source_id, str(local_id), str(integrated_id), method))

# Load patients, staff and ICD-9 entries
def load_parents(connection, source_id, source_data):
    patients = pd.DataFrame(source_data["entities"]["patients"])
    staff = pd.DataFrame(source_data["entities"]["staff"])
    icd9 = pd.DataFrame(source_data["entities"]["icd9"])

    # Format birth dates as YYYY-MM-DD
    patients["date_of_birth"] = pd.to_datetime(
        patients["date_of_birth"],
        format="%Y-%m-%d",
        errors="raise"
    ).dt.strftime("%Y-%m-%d")

    # Keep only the date from each UTC death timestamp
    patients["date_of_death"] = pd.to_datetime(
        patients["date_of_death"],
        format="%Y-%m-%d %H:%M:%S",
        errors="raise"
    ).dt.strftime("%Y-%m-%d")

    # Leave disease_category empty because Source D does not provide it
    if "disease_category" not in icd9.columns:
        icd9["disease_category"] = None

    # List the columns needed for each SQL table
    patient_columns = [
        "first_name",
        "last_name",
        "date_of_birth",
        "date_of_death",
        "gender",
        "address",
        "phone_number",
        "emergency_contact_name",
        "emergency_contact_phone",
        "life_status"
    ]

    staff_columns = ["first_name", "last_name"]

    icd9_columns = [
        "icd9_code",
        "short_description",
        "long_description",
        "disease_category"
    ]

    # Keep the selected columns and the original ID needed for mapping
    patients = patients[["source_local_id"] + patient_columns]
    staff = staff[["source_local_id"] + staff_columns]
    icd9 = icd9[["source_local_id"] + icd9_columns]

    # Replace missing values with None so SQLite stores them as NULL
    patients = patients.astype(object).where(pd.notna(patients), None)
    staff = staff.astype(object).where(pd.notna(staff), None)
    icd9 = icd9.astype(object).where(pd.notna(icd9), None)

    # Process one patient at a time as a dictionary of column values
    for row in patients.to_dict("records"):

        # Collect the patient's values in the same order as the SQL columns
        values = [row[column] for column in patient_columns]

        # Insert the patient and let SQLite assign a new patient_id
        cursor = connection.execute("""
            INSERT INTO Patients (
                first_name, last_name, date_of_birth, date_of_death,
                gender, address, phone_number, emergency_contact_name,
                emergency_contact_phone, life_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, values)

        # Get the patient_id assigned by SQLite
        integrated_id = cursor.lastrowid

        # Link the original patient ID to the new patient ID
        save_mapping(connection, source_id, "Patient",
                         row["source_local_id"], str(integrated_id), "new")

    # Process one staff member at a time
    for row in staff.to_dict("records"):

        # Insert the staff member and let SQLite assign a new staff_id
        cursor = connection.execute("""
            INSERT INTO Staff (first_name, last_name)
            VALUES (?, ?);
        """, (row["first_name"], row["last_name"]))

        # Get the staff_id assigned by SQLite
        integrated_id = cursor.lastrowid

        # Link the original staff ID to the new staff ID
        save_mapping(connection, source_id, "Staff",
                         row["source_local_id"], str(integrated_id), "new")

    # Process one ICD-9 dictionary entry at a time
    for row in icd9.to_dict("records"):

        # Collect the entry's values in the same order as the SQL columns
        values = [row[column] for column in icd9_columns]

        # Insert the entry using its standardized code as the primary key
        existing = connection.execute("""
            SELECT short_description, long_description FROM ICD9_Dictionary
            WHERE icd9_code = ?;
        """, (row["icd9_code"],)).fetchone()
        if existing is None:
            connection.execute("""
                INSERT INTO ICD9_Dictionary (
                    icd9_code, short_description, long_description, disease_category
                ) VALUES (?, ?, ?, ?);
            """, values)
        elif tuple(existing) != (row["short_description"], row["long_description"]):
            raise ValueError("Conflicting ICD-9 titles for " + row["icd9_code"])

        # Link the original code to the standardized code
        save_mapping(connection, source_id, "ICD9_Dictionary",
                         row["source_local_id"], row["icd9_code"], "code_standardization")

# Load admissions with their parent references
def load_admissions(connection, source_id, source_data):
    admissions = pd.DataFrame(source_data["entities"]["admissions"])

    # Validate and format the timestamps already stored in UTC
    admissions["admission_datetime"] = pd.to_datetime(
        admissions["admission_datetime"],
        format="%Y-%m-%d %H:%M:%S",
        errors="raise"
    ).dt.strftime("%Y-%m-%d %H:%M:%S")


    patient_ids = read_ids(connection, source_id, "Patient")

    staff_ids = read_ids(connection, source_id, "Staff")

    # Look up the integrated patient ID for each admission
    mapped_patients = admissions["patient_id"].map(patient_ids)

    # Look up the integrated ID of each admitting professional
    mapped_staff = admissions["admitting_professional_id"].map(staff_ids)

    # Every admission must have a patient mapping
    if mapped_patients.isna().any():
        raise ValueError(
            "Some admissions have no patient mapping. Check the parent import."
        )

    # A missing professional is allowed
    # A supplied professional ID must have a staff mapping
    missing_staff = (
        admissions["admitting_professional_id"].notna()
        & mapped_staff.isna()
    )

    if missing_staff.any():
        raise ValueError(
            "Some admitting professionals have no staff mapping."
        )

    # Replace the source references with the integrated references
    admissions["patient_id"] = mapped_patients
    admissions["admitting_professional_id"] = mapped_staff

    # Select the columns needed by the Admission table
    columns = [
        "patient_id",
        "admitting_professional_id",
        "admission_datetime",
        "admission_type",
        "admission_source",
        "reason_for_visit",
        "current_condition",
        "insurance_info",
        "admission_status"
    ]

    admissions = admissions[["source_local_id"] + columns]

    # Replace missing values with None for SQL NULL
    admissions = admissions.astype(object).where(
        pd.notna(admissions), None
    )

    # Process one admission at a time using its integrated references
    for row in admissions.to_dict("records"):
        row["patient_id"] = int(row["patient_id"])

        # Keep staff IDs as integers and preserve missing values
        if row["admitting_professional_id"] is not None:
            row["admitting_professional_id"] = int(
                row["admitting_professional_id"]
            )

        # Collect the values in the same order as the SQL columns
        values = [row[column] for column in columns]

        # Insert the admission and let SQLite assign its new ID
        cursor = connection.execute("""
            INSERT INTO Admission (
                patient_id,
                admitting_professional_id,
                admission_datetime,
                admission_type,
                admission_source,
                reason_for_visit,
                current_condition,
                insurance_info,
                admission_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, values)

        integrated_id = cursor.lastrowid

        # Link the original admission ID to its new ID
        save_mapping(connection, source_id, "Admission",
                         row["source_local_id"], str(integrated_id), "new")

# Load orders and examinations
def load_examinations(connection, source_id, source_data):
    orders = pd.DataFrame(source_data["entities"]["orders"])
    exams = pd.DataFrame(source_data["entities"]["exams"])

    # Validate the timestamps already stored in UTC
    orders["requested_date_time"] = pd.to_datetime(
        orders["requested_date_time"],
        format="%Y-%m-%d %H:%M:%S",
        errors="raise"
    ).dt.strftime("%Y-%m-%d %H:%M:%S")

    exams["examined_datetime"] = pd.to_datetime(
        exams["examined_datetime"],
        format="%Y-%m-%d %H:%M:%S",
        errors="raise"
    ).dt.strftime("%Y-%m-%d %H:%M:%S")


    admission_ids = read_ids(connection, source_id, "Admission")

    staff_ids = read_ids(connection, source_id, "Staff")

    # Replace the source references with integrated references
    orders["admission_id"] = orders["admission_id"].map(admission_ids)
    orders["ordering_doctor_id"] = orders["ordering_doctor_id"].map(
        staff_ids
    )
    exams["technician_id"] = exams["technician_id"].map(staff_ids)

    # All these references are required by our schema
    if orders[["admission_id", "ordering_doctor_id"]].isna().any().any():
        raise ValueError("An order has no admission or doctor mapping.")

    if exams["technician_id"].isna().any():
        raise ValueError("An examination has no technician mapping.")

    # Replace missing optional values with None for SQL NULL
    orders = orders.astype(object).where(pd.notna(orders), None)
    exams = exams.astype(object).where(pd.notna(exams), None)
    order_ids = {}

    # Insert one order at a time using its mapped admission and doctor
    for row in orders.to_dict("records"):
        cursor = connection.execute("""
            INSERT INTO DiagnosticOrder (
                admission_id,
                ordering_doctor_id,
                requested_date_time,
                reason_for_examination,
                priority,
                order_status
            )
            VALUES (?, ?, ?, ?, ?, ?);
        """, (
            int(row["admission_id"]),
            int(row["ordering_doctor_id"]),
            row["requested_date_time"],
            row["reason_for_examination"],
            row["priority"],
            row["order_status"]
        ))

        integrated_id = cursor.lastrowid

        # Keep the new order ID for the examinations loaded next
        order_ids[row["order_id"]] = integrated_id

        # Save the original order ID and its integrated ID
        save_mapping(connection, source_id, "DiagnosticOrder",
                         row["source_local_id"], str(integrated_id), "new")

    # Replace each examination's source order ID with its new ID
    exams["order_id"] = exams["order_id"].map(order_ids)

    if exams["order_id"].isna().any():
        raise ValueError("An examination has no diagnostic order mapping.")

    # Insert each examination into its two related SQL tables
    for row in exams.to_dict("records"):

        # Create the general examination row linked to its order
        cursor = connection.execute("""
            INSERT INTO DiagnosticExamination (
                examination_type,
                order_id
            )
            VALUES (?, ?);
        """, (
            "RadiologyExamination",
            int(row["order_id"])
        ))

        integrated_id = cursor.lastrowid

        # Use the same ID for the radiology details
        connection.execute("""
            INSERT INTO RadiologyExamination (
                exam_id,
                technician_id,
                examined_datetime,
                examination_type,
                body_area,
                exam_status,
                image_url,
                report
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            integrated_id,
            int(row["technician_id"]),
            row["examined_datetime"],
            row["examination_type"],
            row["body_area"],
            row["exam_status"],
            row["image_url"],
            row["report"]
        ))

        # Save one mapping for the source examination
        # Its integrated ID is shared by both examination tables
        save_mapping(connection, source_id, "RadiologyExamination",
                         row["source_local_id"], str(integrated_id), "new")

# Load diagnoses and discharge records
def load_diagnoses_discharges(connection, source_id, source_data):
    diagnoses = pd.DataFrame(source_data["entities"]["diagnoses"])
    discharges = pd.DataFrame(source_data["entities"]["discharges"])

    # Validate the timestamps already stored in UTC
    diagnoses["diagnosis_datetime"] = pd.to_datetime(
        diagnoses["diagnosis_datetime"],
        format="%Y-%m-%d %H:%M:%S",
        errors="raise"
    ).dt.strftime("%Y-%m-%d %H:%M:%S")

    discharges["discharge_datetime"] = pd.to_datetime(
        discharges["discharge_datetime"],
        format="%Y-%m-%d %H:%M:%S",
        errors="raise"
    ).dt.strftime("%Y-%m-%d %H:%M:%S")


    admission_ids = read_ids(connection, source_id, "Admission")

    staff_ids = read_ids(connection, source_id, "Staff")

    # Replace the source admission and doctor IDs
    diagnoses["admission_id"] = diagnoses["admission_id"].map(
        admission_ids
    )
    diagnoses["diagnosing_doctor_id"] = diagnoses[
        "diagnosing_doctor_id"
    ].map(staff_ids)

    discharges["admission_id"] = discharges["admission_id"].map(
        admission_ids
    )
    discharges["discharging_physician_id"] = discharges[
        "discharging_physician_id"
    ].map(staff_ids)

    # Stop if any required reference has no mapping
    if diagnoses[
        ["admission_id", "diagnosing_doctor_id"]
    ].isna().any().any():
        raise ValueError("A diagnosis has no admission or doctor mapping.")

    if discharges[
        ["admission_id", "discharging_physician_id"]
    ].isna().any().any():
        raise ValueError("A discharge has no admission or doctor mapping.")

    # Check that each diagnosis uses a code in the dictionary
    valid_codes = []

    # Collect the ICD-9 codes already stored in the database
    for row in connection.execute("""
        SELECT icd9_code
        FROM ICD9_Dictionary;
    """):
        valid_codes.append(row[0])

    if not diagnoses["icd9_code"].isin(valid_codes).all():
        raise ValueError("A diagnosis uses an ICD-9 code not in the dictionary.")

    # Replace missing optional values with None for SQL NULL
    diagnoses = diagnoses.astype(object).where(
        pd.notna(diagnoses), None
    )
    discharges = discharges.astype(object).where(
        pd.notna(discharges), None
    )

    # Insert one diagnosis at a time using its mapped references
    for row in diagnoses.to_dict("records"):
        cursor = connection.execute("""
            INSERT INTO Diagnosis (
                admission_id,
                icd9_code,
                diagnosing_doctor_id,
                diagnosis_datetime,
                diagnosis_type
            )
            VALUES (?, ?, ?, ?, ?);
        """, (
            int(row["admission_id"]),
            row["icd9_code"],
            int(row["diagnosing_doctor_id"]),
            row["diagnosis_datetime"],
            row["diagnosis_type"]
        ))

        integrated_id = cursor.lastrowid

        # Link the original diagnosis ID to its new ID
        save_mapping(connection, source_id, "Diagnosis",
                         row["source_local_id"], str(integrated_id), "new")

    # Insert one discharge record at a time using its mapped references
    for row in discharges.to_dict("records"):
        cursor = connection.execute("""
            INSERT INTO DischargeRecords (
                admission_id,
                discharging_physician_id,
                discharge_datetime,
                discharge_destination,
                condition_at_discharge,
                prescribed_medications,
                followup_instructions,
                followup_appointments
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            int(row["admission_id"]),
            int(row["discharging_physician_id"]),
            row["discharge_datetime"],
            row["discharge_destination"],
            row["condition_at_discharge"],
            row["prescribed_medications"],
            row["followup_instructions"],
            row["followup_appointments"]
        ))

        integrated_id = cursor.lastrowid

        # Link the original discharge ID to its new ID
        save_mapping(connection, source_id, "DischargeRecords",
                         row["source_local_id"], str(integrated_id), "new")

# Load triage assessments and unit stays
def load_triage_stays(connection, source_id, source_data):
    triage = pd.DataFrame(source_data["entities"]["triage"])
    stays = pd.DataFrame(source_data["entities"]["unit_stays"])

    # Validate each timestamp column while preserving UTC
    for dataframe, column in [
        (triage, "assessment_datetime"),
        (stays, "entry_datetime"),
        (stays, "exit_datetime")
    ]:
        dataframe[column] = pd.to_datetime(
            dataframe[column],
            format="%Y-%m-%d %H:%M:%S",
            errors="raise"
        ).dt.strftime("%Y-%m-%d %H:%M:%S")


    admission_ids = read_ids(connection, source_id, "Admission")

    staff_ids = read_ids(connection, source_id, "Staff")

    # Replace source admission and staff IDs with integrated IDs
    triage["admission_id"] = triage["admission_id"].map(admission_ids)
    triage["nurse_id"] = triage["nurse_id"].map(staff_ids)

    stays["admission_id"] = stays["admission_id"].map(admission_ids)
    stays["attending_staff_id"] = stays["attending_staff_id"].map(
        staff_ids
    )

    # Stop if a required reference has no mapping
    if triage[["admission_id", "nurse_id"]].isna().any().any():
        raise ValueError("A triage assessment has no admission or nurse mapping.")

    if stays[
        ["admission_id", "attending_staff_id"]
    ].isna().any().any():
        raise ValueError("A unit stay has no admission or staff mapping.")

    # Select the columns required by our SQL tables
    triage_columns = [
        "admission_id",
        "nurse_id",
        "assessment_datetime",
        "blood_pressure",
        "heart_rate",
        "respiratory_rate",
        "body_temperature",
        "oxygen_saturation",
        "pain_level",
        "reported_symptoms",
        "known_allergies",
        "current_medications",
        "triage_priority_level"
    ]

    stay_columns = [
        "admission_id",
        "attending_staff_id",
        "unit_type",
        "ward_name",
        "room_number",
        "bed_number",
        "entry_datetime",
        "exit_datetime",
        "transfer_reason"
    ]

    triage = triage[["source_local_id"] + triage_columns]
    stays = stays[["source_local_id"] + stay_columns]

    # Replace missing optional values with None for SQL NULL
    triage = triage.astype(object).where(pd.notna(triage), None)
    stays = stays.astype(object).where(pd.notna(stays), None)

    # Insert one triage assessment at a time
    for row in triage.to_dict("records"):
        row["admission_id"] = int(row["admission_id"])
        row["nurse_id"] = int(row["nurse_id"])

        # Collect the values in the same order as the SQL columns
        values = [row[column] for column in triage_columns]

        cursor = connection.execute("""
            INSERT INTO TriageAssessments (
                admission_id,
                nurse_id,
                assessment_datetime,
                blood_pressure,
                heart_rate,
                respiratory_rate,
                body_temperature,
                oxygen_saturation,
                pain_level,
                reported_symptoms,
                known_allergies,
                current_medications,
                triage_priority_level
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, values)

        integrated_id = cursor.lastrowid

        # Link the original triage ID to its new ID
        save_mapping(connection, source_id, "TriageAssessments",
                         row["source_local_id"], str(integrated_id), "new")

    # Insert one unit stay at a time
    for row in stays.to_dict("records"):
        row["admission_id"] = int(row["admission_id"])
        row["attending_staff_id"] = int(row["attending_staff_id"])

        # Collect the values in the same order as the SQL columns
        values = [row[column] for column in stay_columns]

        cursor = connection.execute("""
            INSERT INTO UnitStays (
                admission_id,
                attending_staff_id,
                unit_type,
                ward_name,
                room_number,
                bed_number,
                entry_datetime,
                exit_datetime,
                transfer_reason
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, values)

        integrated_id = cursor.lastrowid

        # Link the original unit stay ID to its new ID
        save_mapping(connection, source_id, "UnitStays",
                         row["source_local_id"], str(integrated_id), "new")

# Load clinical notes and surgical procedures
def load_notes_procedures(connection, source_id, source_data):
    notes = pd.DataFrame(source_data["entities"]["notes"])
    procedures = pd.DataFrame(source_data["entities"]["procedures"])

    # Validate each timestamp column while preserving UTC
    for dataframe, column in [
        (notes, "creation_datetime"),
        (procedures, "procedure_date_time")
    ]:
        dataframe[column] = pd.to_datetime(
            dataframe[column],
            format="%Y-%m-%d %H:%M:%S",
            errors="raise"
        ).dt.strftime("%Y-%m-%d %H:%M:%S")


    admission_ids = read_ids(connection, source_id, "Admission")

    staff_ids = read_ids(connection, source_id, "Staff")

    # Replace source references with integrated references
    notes["admission_id"] = notes["admission_id"].map(admission_ids)
    notes["author_staff_id"] = notes["author_staff_id"].map(staff_ids)

    procedures["admission_id"] = procedures["admission_id"].map(
        admission_ids
    )

    # Stop if a required reference has no mapping
    if notes[
        ["admission_id", "author_staff_id"]
    ].isna().any().any():
        raise ValueError("A clinical note has no admission or author mapping.")

    if procedures["admission_id"].isna().any():
        raise ValueError("A procedure has no admission mapping.")

    # Select the columns required by our SQL tables
    note_columns = [
        "admission_id",
        "author_staff_id",
        "note_type",
        "creation_datetime",
        "note_content",
        "symptoms",
        "physical_examination",
        "initial_findings",
        "suspected_condition",
        "initial_treatment_plan",
        "planned_examinations"
    ]

    procedure_columns = [
        "admission_id",
        "procedure_name",
        "procedure_date_time"
    ]

    notes = notes[["source_local_id"] + note_columns]
    procedures = procedures[["source_local_id"] + procedure_columns]

    # Replace missing optional values with None for SQL NULL
    notes = notes.astype(object).where(pd.notna(notes), None)
    procedures = procedures.astype(object).where(
        pd.notna(procedures), None
    )

    # Insert one clinical note at a time
    for row in notes.to_dict("records"):
        row["admission_id"] = int(row["admission_id"])
        row["author_staff_id"] = int(row["author_staff_id"])

        # Collect the values in the same order as the SQL columns
        values = [row[column] for column in note_columns]

        cursor = connection.execute("""
            INSERT INTO ClinicalNote (
                admission_id,
                author_staff_id,
                note_type,
                creation_datetime,
                note_content,
                symptoms,
                physical_examination,
                initial_findings,
                suspected_condition,
                initial_treatment_plan,
                planned_examinations
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, values)

        integrated_id = cursor.lastrowid

        # Link the original note ID to its new ID
        save_mapping(connection, source_id, "ClinicalNote",
                         row["source_local_id"], str(integrated_id), "new")

    # Insert one surgical procedure at a time
    for row in procedures.to_dict("records"):
        row["admission_id"] = int(row["admission_id"])

        # Collect the values in the same order as the SQL columns
        values = [row[column] for column in procedure_columns]

        cursor = connection.execute("""
            INSERT INTO SurgicalProcedures (
                admission_id,
                procedure_name,
                procedure_date_time
            )
            VALUES (?, ?, ?);
        """, values)

        integrated_id = cursor.lastrowid

        # Link the original procedure ID to its new ID
        save_mapping(connection, source_id, "SurgicalProcedures",
                         row["source_local_id"], str(integrated_id), "new")
# Validate Source D and the shared database
def validate_source_d(connection, source_data):
    # Read the SQL checks and keep the results as evidence
    with open(os.path.join(PROJECT_FOLDER, "validation", "validation.sql"), encoding="utf-8") as file:
        validation_sql = file.read()
    result_folder = os.path.join(PROJECT_FOLDER, "validation_results", "source_D")
    os.makedirs(result_folder, exist_ok=True)
    source = connection.execute("""
        SELECT source_system_id
        FROM SourceSystem
        WHERE source_code = ?;
    """, ("D",)).fetchone()

    if source is None:
        raise ValueError("Source D is not registered.")

    source_id = source[0]
    all_passed = True
    count_results = []

    # Match each JSON entity to its mapping label, SQL table and primary key
    entities = [
        ("patients", "Patient", "Patients", "patient_id"),
        ("staff", "Staff", "Staff", "staff_id"),
        ("icd9", "ICD9_Dictionary", "ICD9_Dictionary", "icd9_code"),
        ("admissions", "Admission", "Admission", "admission_id"),
        ("triage", "TriageAssessments", "TriageAssessments", "triage_id"),
        ("unit_stays", "UnitStays", "UnitStays", "stay_id"),
        ("orders", "DiagnosticOrder", "DiagnosticOrder", "order_id"),
        ("exams", "RadiologyExamination", "RadiologyExamination", "exam_id"),
        ("procedures", "SurgicalProcedures", "SurgicalProcedures", "procedure_id"),
        ("diagnoses", "Diagnosis", "Diagnosis", "diagnosis_id"),
        ("notes", "ClinicalNote", "ClinicalNote", "note_id"),
        ("discharges", "DischargeRecords", "DischargeRecords", "discharge_id")
    ]

    # 2. Compare each source entity with its mappings and database records
    for entity, mapping_label, table, primary_key in entities:
        records = source_data["entities"][entity]
        expected_count = len(records)
        source_frame = pd.DataFrame(records)
        if source_frame.empty or "source_local_id" not in source_frame.columns:
            raise ValueError("Missing source records or IDs for " + entity)
        source_ids = source_frame["source_local_id"]
        ids_valid = (
            source_ids.notna().all()
            and not source_ids.astype(str).str.strip().eq("").any()
            and not source_ids.astype(str).duplicated().any()
        )

        expected_ids = set()

        # Collect the original IDs that should appear in IdentifierMap
        for record in records:
            expected_ids.add(str(record["source_local_id"]))

        mappings = pd.read_sql_query("""
            SELECT source_local_id, integrated_id
            FROM IdentifierMap
            WHERE source_system_id = ?
              AND entity_type = ?;
        """, connection, params=(source_id, mapping_label))

        actual_ids = set(mappings["source_local_id"].astype(str))

        missing_ids = expected_ids - actual_ids
        unexpected_ids = actual_ids - expected_ids

        # Count actual database records reached through these mappings
        # Table and column names come only from the fixed list above
        query = """
            SELECT COUNT(DISTINCT t.{}) AS stored_records
            FROM IdentifierMap m
            INNER JOIN {} t
                ON t.{} = m.integrated_id
            WHERE m.source_system_id = ?
              AND m.entity_type = ?;
        """.format(primary_key, table, primary_key)

        stored_count = connection.execute(
            query, (source_id, mapping_label)
        ).fetchone()[0]

        passed = (
            ids_valid
            and expected_count == len(mappings)
            and expected_count == stored_count
            and len(missing_ids) == 0
            and len(unexpected_ids) == 0
        )

        if not passed:
            all_passed = False

        count_results.append({
            "entity": entity,
            "accepted_records": expected_count,
            "alias_mappings": 0,
            "mapping_records": len(mappings),
            "stored_records": stored_count,
            "missing_source_ids": len(missing_ids),
            "unexpected_source_ids": len(unexpected_ids),
            "passed": passed
        })

    # Display and save the count comparison
    counts = pd.DataFrame(count_results)

    print("\nSource D record counts:")
    print(counts.to_string(index=False))

    counts.to_csv(
        result_folder + "/record_counts.csv",
        index=False
    )

    # 3. Check foreign key relationships
    foreign_keys = pd.read_sql_query(
        "PRAGMA foreign_key_check;",
        connection
    )

    foreign_keys.to_csv(
        result_folder + "/foreign_key_violations.csv",
        index=False
    )

    print("\nForeign key violations:", len(foreign_keys))

    if not foreign_keys.empty:
        all_passed = False

    # 4. Check the SQLite database structure
    integrity = pd.read_sql_query(
        "PRAGMA integrity_check;",
        connection
    )

    integrity.to_csv(
        result_folder + "/database_integrity.csv",
        index=False
    )

    integrity_passed = integrity.iloc[:, 0].tolist() == ["ok"]

    print("Database integrity:", "PASS" if integrity_passed else "FAIL")

    if not integrity_passed:
        all_passed = False

    # 5. Run each clinical validation query and save its result
    clinical_results = []
    query_number = 0

    # Each statement in our validation.sql ends with a semicolon
    for query in validation_sql.split(";"):
        if not query.strip():
            continue

        query_number += 1

        results = pd.read_sql_query(query, connection)
        passed = results.empty

        results.to_csv(
            result_folder + "/check_" + str(query_number) + ".csv",
            index=False
        )

        clinical_results.append({
            "check": query_number,
            "problem_rows": len(results),
            "passed": passed
        })

        print(
            "Clinical check",
            query_number,
            "| problem rows:",
            len(results),
            "|",
            "PASS" if passed else "FAIL"
        )

        if not passed:
            all_passed = False

    # Check that all ten validation queries were included
    if query_number != 10:
        all_passed = False
        print("Expected exactly ten validation queries in validation.sql")

    pd.DataFrame(clinical_results).to_csv(
        result_folder + "/clinical_summary.csv",
        index=False
    )

    # 6. Display the overall result
    print("\nSource D validation:", "PASS" if all_passed else "FAIL")
    if not all_passed:
        print("Some checks failed. Review the saved results.")
    return all_passed
# Run the script and handle database errors
def main():
    os.chdir(PROJECT_FOLDER)
    if not os.path.isfile("hospital_integrated.db"):
        raise SystemExit("Run setup_database.py first")

    # Read the accepted records once for the entire import
    with open("sources/source_D/cleaned/source_D.json", encoding="utf-8") as file:
        source_data = json.load(file)

    # The export is already standardized so do not convert UTC timestamps again
    metadata = source_data["source"]
    if (metadata["code"] != "D" or metadata["continent"] != "South America"
            or metadata["cleaned_timestamp_zone"] != "UTC"):
        raise ValueError("Expected Source D from South America with UTC timestamps")

    connection = sqlite3.connect("hospital_integrated.db")
    connection.execute("PRAGMA foreign_keys = ON;")
    try:
        # Start before checking mappings so another writer cannot load the same source
        connection.execute("BEGIN IMMEDIATE;")
        source = connection.execute("""
            SELECT source_system_id FROM SourceSystem WHERE source_code = ?;
        """, ("D",)).fetchone()
        if source is None:
            # Register D when adding it to an existing A-C database
            connection.execute("INSERT INTO SourceSystem VALUES (4, 'D', 'South America', 'JSON')")
            source = (4,)
        source_id = source[0]

        # Require a nonempty export and unique source IDs before inserting records
        for entity, records in source_data["entities"].items():
            frame = pd.DataFrame(records)
            if frame.empty or "source_local_id" not in frame.columns:
                raise ValueError("Missing records or source IDs for " + entity)
            ids = frame["source_local_id"]
            if ids.isna().any() or ids.astype(str).str.strip().eq("").any():
                raise ValueError("Missing source IDs for " + entity)
            if ids.astype(str).duplicated().any():
                raise ValueError("Duplicate source IDs for " + entity)

        existing = connection.execute("""
            SELECT COUNT(*) FROM IdentifierMap WHERE source_system_id = ?;
        """, (source_id,)).fetchone()[0]

        if existing:
            # Check the existing import without adding duplicate rows
            if not validate_source_d(connection, source_data):
                raise ValueError("Existing import is incomplete or invalid - review validation results")
            print("Source D already exists - no records inserted")
            print("Changed source values require a deliberate rebuild, not another append")
        else:
            # Load parents before the records that reference them
            load_parents(connection, source_id, source_data)
            load_admissions(connection, source_id, source_data)
            load_examinations(connection, source_id, source_data)
            load_diagnoses_discharges(connection, source_id, source_data)
            load_triage_stays(connection, source_id, source_data)
            load_notes_procedures(connection, source_id, source_data)

            # Check counts and relationships before saving any part of the import
            if not validate_source_d(connection, source_data):
                raise ValueError("Validation failed - no Source D records were saved")
            print("Source D import complete")
        connection.commit()
    except Exception:
        # Undo every insert from this attempt if any group fails
        connection.rollback()
        print("Import stopped - this attempt was rolled back")
        raise
    finally:
        connection.close()

if __name__ == '__main__':
    main()
