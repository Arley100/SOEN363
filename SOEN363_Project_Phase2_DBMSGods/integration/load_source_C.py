from pathlib import Path
import os
import sqlite3
import pandas as pd

# Find the project folder from this script's location
PROJECT_FOLDER = Path(__file__).resolve().parents[1]

# 1. Match the cleaned XML export columns to our common schema
FIELDS = {'patients': ('patients',
              {'patient_no': 'patient_id',
               'given': 'first_name',
               'surname': 'last_name',
               'birth_date': 'date_of_birth',
               'sex': 'gender',
               'address': 'address',
               'cell': 'phone_number',
               'kin_name': 'emergency_contact_name',
               'kin_cell': 'emergency_contact_phone',
               'vital_status': 'life_status'}),
 'staff': ('staff', {'staff_no': 'staff_id', 'given': 'first_name', 'surname': 'last_name'}),
 'admissions': ('admissions',
                {'admission_no': 'admission_id',
                 'patient_no': 'patient_id',
                 'admit_dt': 'admission_datetime',
                 'category': 'admission_type',
                 'arrived_via': 'admission_source',
                 'complaint': 'reason_for_visit',
                 'medical_aid': 'insurance_info',
                 'status': 'admission_status'}),
 'triage': ('triage',
            {'triage_no': 'triage_id',
             'admission_no': 'admission_id',
             'nurse': 'nurse_id',
             'assessed_dt': 'assessment_datetime',
             'bp': 'blood_pressure',
             'pulse': 'heart_rate',
             'resp_rate': 'respiratory_rate',
             'temp_c': 'body_temperature',
             'spo2': 'oxygen_saturation',
             'pain': 'pain_level',
             'symptoms': 'reported_symptoms',
             'allergies': 'known_allergies',
             'current_meds': 'current_medications',
             'sats': 'triage_priority_level'}),
 'unit_stays': ('unit_stays',
                {'stay_no': 'stay_id',
                 'admission_no': 'admission_id',
                 'doctor': 'attending_staff_id',
                 'unit': 'unit_type',
                 'ward': 'ward_name',
                 'room': 'room_number',
                 'bed': 'bed_number',
                 'in_dt': 'entry_datetime',
                 'out_dt': 'exit_datetime',
                 'transfer_reason': 'transfer_reason'}),
 'orders': ('diagnostic_requests',
            {'request_no': 'order_id',
             'admission_no': 'admission_id',
             'doctor': 'ordering_doctor_id',
             'requested_dt': 'requested_date_time',
             'reason': 'reason_for_examination',
             'priority': 'priority',
             'status': 'order_status'}),
 'exams': ('imaging',
           {'imaging_no': 'exam_id',
            'admission_no': 'admission_id',
            'request_no': 'order_id',
            'radiographer': 'technician_id',
            'modality': 'examination_type',
            'body_part': 'body_area',
            'performed_dt': 'examined_datetime',
            'status': 'exam_status',
            'image_ref': 'image_url',
            'report': 'report'}),
 'procedures': ('procedures',
                {'proc_no': 'procedure_id',
                 'admission_no': 'admission_id',
                 'proc_name': 'procedure_name',
                 'proc_dt': 'procedure_date_time'}),
 'diagnoses': ('diagnoses',
               {'dx_no': 'diagnosis_id',
                'admission_no': 'admission_id',
                'doctor': 'diagnosing_doctor_id',
                'code': 'icd9_code',
                'kind': 'diagnosis_type',
                'dx_dt': 'diagnosis_datetime'}),
 'notes': ('clinical_notes',
           {'note_no': 'note_id',
            'admission_no': 'admission_id',
            'author': 'author_staff_id',
            'note_type': 'note_type',
            'written_dt': 'creation_datetime',
            'text': 'note_content',
            'planned_investigations': 'planned_examinations'}),
 'discharges': ('discharges',
                {'discharge_no': 'discharge_id',
                 'admission_no': 'admission_id',
                 'doctor': 'discharging_physician_id',
                 'discharge_dt': 'discharge_datetime',
                 'destination': 'discharge_destination',
                 'condition': 'condition_at_discharge',
                 'medication': 'prescribed_medications',
                 'follow_up': 'followup_instructions',
                 'appointments': 'followup_appointments'})}

TIMES = {'admissions': ['admission_datetime'],
 'triage': ['assessment_datetime'],
 'unit_stays': ['entry_datetime', 'exit_datetime'],
 'orders': ['requested_date_time'],
 'exams': ['examined_datetime'],
 'procedures': ['procedure_date_time'],
 'diagnoses': ['diagnosis_datetime'],
 'notes': ['creation_datetime'],
 'discharges': ['discharge_datetime']}

# 2. Prepare the cleaned source for integration
def prepare_source_c():
    folder = PROJECT_FOLDER / 'sources/source_C/source_xml/out/clean'
    results = PROJECT_FOLDER / 'validation_results/source_C'
    results.mkdir(parents=True, exist_ok=True)
    frames = {}
    identifiers = {}

    # Read each entity as text and retain its original prefixed identifier
    for entity, (filename, columns) in FIELDS.items():
        frame = pd.read_csv(folder / (filename + '.csv'), dtype=str, keep_default_na=False)
        if frame.empty:
            raise ValueError('Missing cleaned records for ' + entity)
        if not frame['continent'].eq('Africa').all() or not frame['source_system'].eq('GautengProvincialHIS').all():
            raise ValueError('Unexpected Source C metadata in ' + entity)
        frame = frame.where(frame.ne(''), None).rename(columns=columns)
        frame['source_local_id'] = frame['source_id']
        key = next(iter(columns.values()))
        if frame[[key, 'source_local_id']].isna().any().any():
            raise ValueError('Missing source identifier in ' + entity)
        if frame[key].duplicated().any() or frame['source_local_id'].duplicated().any():
            raise ValueError('Duplicate source identifier in ' + entity)
        identifiers[entity] = dict(zip(frame[key], frame['source_local_id']))
        frame[key] = frame['source_local_id']
        frames[entity] = frame

    # Keep the cleaner's duplicate registrations linked to their surviving patient
    aliases = pd.read_csv(folder / 'patient_merge_map.csv', dtype=str, keep_default_na=False)
    aliases = aliases.rename(columns={'duplicate_patient_no':'original_pat_no', 'kept_patient_no':'surviving_pat_no'})
    patient_ids = set(frames['patients']['source_local_id'])
    if (aliases['original_pat_no'].eq('').any() or aliases['original_pat_no'].duplicated().any()
            or aliases['original_pat_no'].isin(patient_ids).any()
            or not aliases['surviving_pat_no'].isin(patient_ids).all()):
        raise ValueError('Invalid patient merge map')

    # Resolve numeric references through the source exports before assigning database IDs
    references = {
        'admissions': {'patient_id':'patients'},
        'triage': {'admission_id':'admissions', 'nurse_id':'staff'},
        'unit_stays': {'admission_id':'admissions', 'attending_staff_id':'staff'},
        'orders': {'admission_id':'admissions', 'ordering_doctor_id':'staff'},
        'exams': {'admission_id':'admissions', 'order_id':'orders', 'technician_id':'staff'},
        'procedures': {'admission_id':'admissions'},
        'diagnoses': {'admission_id':'admissions', 'diagnosing_doctor_id':'staff'},
        'notes': {'admission_id':'admissions', 'author_staff_id':'staff'},
        'discharges': {'admission_id':'admissions', 'discharging_physician_id':'staff'}
    }
    for entity, columns in references.items():
        for column, parent in columns.items():
            mapped = frames[entity][column].map(identifiers[parent])
            if mapped.isna().any():
                raise ValueError('Unresolved ' + column + ' in ' + entity)
            frames[entity][column] = mapped

    # Convert local SAST timestamps to UTC exactly once without changing birth dates
    for entity, columns in TIMES.items():
        for column in columns:
            values = frames[entity][column]
            if column != 'exit_datetime' and values.isna().any():
                raise ValueError('Missing required timestamp in ' + entity)
            parsed = pd.to_datetime(values, format='%Y-%m-%d %H:%M', errors='raise')
            frames[entity][column] = (parsed - pd.Timedelta(hours=2)).dt.strftime('%Y-%m-%d %H:%M:%S')
    frames['patients']['date_of_birth'] = pd.to_datetime(
        frames['patients']['date_of_birth'], format='%Y-%m-%d', errors='raise'
    ).dt.strftime('%Y-%m-%d')

    # Preserve absent clinical facts as NULL and keep the complete supplied note text
    frames['patients']['date_of_death'] = None
    frames['admissions']['admitting_professional_id'] = None
    frames['admissions']['current_condition'] = None
    for column in ['symptoms', 'physical_examination', 'initial_findings',
                   'suspected_condition', 'initial_treatment_plan']:
        frames['notes'][column] = None

    # Check the cleaned categories against the common database values
    categories = {
        ('patients', 'life_status'): ['Alive', 'Deceased'],
        ('admissions', 'admission_type'): ['Emergency', 'Urgent', 'Elective', 'Outpatient', 'Newborn'],
        ('admissions', 'admission_status'): ['Completed', 'Active'],
        ('unit_stays', 'unit_type'): ['ED', 'ICU', 'CCU', 'General Ward'],
        ('diagnoses', 'diagnosis_type'): ['Primary', 'Secondary'],
        ('triage', 'triage_priority_level'): ['Low', 'Medium', 'High', 'Emergency']
    }
    for (entity, column), allowed in categories.items():
        if not frames[entity][column].isin(allowed).all():
            raise ValueError('Unexpected category in ' + entity + '.' + column)

    # Convert optional readings to numbers while preserving missing values
    for column in ['heart_rate', 'respiratory_rate', 'body_temperature', 'oxygen_saturation', 'pain_level']:
        frames['triage'][column] = pd.to_numeric(frames['triage'][column], errors='raise')

    # Confirm each examination belongs to the same admission as its request
    orders = frames['orders'].set_index('order_id')
    exams = frames['exams']
    if not exams['admission_id'].eq(exams['order_id'].map(orders['admission_id'])).all():
        raise ValueError('Examination and request admissions disagree')
    if exams['examined_datetime'].lt(exams['order_id'].map(orders['requested_date_time'])).any():
        raise ValueError('Examination occurred before its request')

    # Verify the supplied dictionary titles against the provided CMS reference files
    dictionary = pd.read_csv(folder / 'icd9_dictionary.csv', dtype=str, keep_default_na=False)
    dictionary = dictionary.where(dictionary.ne(''), None)
    if dictionary['icd9_code'].isna().any() or dictionary['icd9_code'].duplicated().any():
        raise ValueError('Invalid ICD-9 dictionary identifiers')
    reference = PROJECT_FOLDER / 'sources/source_C/reference/icd9_cms_v32'
    for kind, column in [('SHORT', 'short_description'), ('LONG', 'long_description')]:
        titles = {}
        with open(reference / ('CMS32_DESC_' + kind + '_DX.txt'), encoding='latin-1') as file:
            for line in file:
                parts = line.strip().split(None, 1)
                if len(parts) == 2:
                    titles[parts[0]] = parts[1]
        expected = dictionary['icd9_code'].str.replace('.', '', regex=False).map(titles)
        if expected.isna().any() or not dictionary[column].eq(expected).all():
            raise ValueError('ICD-9 titles do not match the CMS reference')
    if not frames['diagnoses']['icd9_code'].isin(dictionary['icd9_code']).all():
        raise ValueError('Diagnosis code missing from the source dictionary')
    dictionary['source_local_id'] = dictionary['icd9_code']
    frames['icd9'] = dictionary

    # Save the input counts separately from dictionary entries and patient aliases
    counts = []
    entities = {}
    for entity, frame in frames.items():
        frame = frame.astype(object).where(pd.notna(frame), None)
        entities[entity] = frame.to_dict('records')
        counts.append({'entity':entity, 'cleaned_records':len(frame), 'prepared_records':len(frame)})
    pd.DataFrame(counts).to_csv(results / 'integration_counts.csv', index=False)
    return {'entities':entities}, aliases

# 3. Identifier lookups and mappings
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

def save_mapping(connection, source_id, entity_type, local_id, integrated_id, method):
    # Keep the source identifier beside the ID assigned in the shared database
    connection.execute("""
        INSERT INTO IdentifierMap (
            entity_type, source_system_id, source_local_id,
            integrated_id, match_method
        )
        VALUES (?, ?, ?, ?, ?);
    """, (entity_type, source_id, str(local_id), str(integrated_id), method))

# 4. Patients, staff and dictionary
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

    # Keep missing death dates as NULL
    patients["date_of_death"] = pd.to_datetime(
        patients["date_of_death"],
        format="%Y-%m-%d %H:%M:%S",
        errors="raise"
    ).dt.strftime("%Y-%m-%d")

    # Preserve the supplied disease category when it is available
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

# 5. Admissions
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

# 6. Orders and examinations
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

# 7. Diagnoses and discharges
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

# 8. Triage and unit stays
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

# 9. Clinical notes and procedures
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
# 10. Preserve the source patient merge mappings
def load_patient_aliases(connection, source_id, aliases):
    patient_ids = read_ids(connection, source_id, 'Patient')
    # Map each duplicate registration to its already inserted surviving patient
    for row in aliases.to_dict('records'):
        save_mapping(connection, source_id, 'Patient', row['original_pat_no'],
                     patient_ids[row['surviving_pat_no']], 'source_patient_merge')

# 11. Validate the import before committing
TABLES = [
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
def validate_source_c(connection, source_data, aliases):
    results = PROJECT_FOLDER / 'validation_results/source_C'
    source_id = connection.execute("SELECT source_system_id FROM SourceSystem WHERE source_code='C'").fetchone()[0]
    checks = []
    passed = True
    # Compare each accepted entity with its original IDs and actual stored records
    for entity, label, table, key in TABLES:
        expected = {str(row['source_local_id']) for row in source_data['entities'][entity]}
        extra = set(aliases['original_pat_no']) if entity == 'patients' else set()
        rows = connection.execute('SELECT source_local_id, integrated_id FROM IdentifierMap WHERE source_system_id=? AND entity_type=?', (source_id,label)).fetchall()
        actual = {row[0] for row in rows}
        count = connection.execute('SELECT COUNT(DISTINCT t.' + key + ') FROM ' + table + ' t JOIN IdentifierMap m ON CAST(t.' + key + ' AS TEXT)=m.integrated_id WHERE m.source_system_id=? AND m.entity_type=?', (source_id,label)).fetchone()[0]
        ok = actual == expected | extra and count == len(expected) and len(rows) == len(expected | extra)
        checks.append({'entity':entity,'accepted_records':len(expected),'alias_mappings':len(extra),'mapping_records':len(rows),'stored_records':count,'missing_source_ids':len((expected | extra) - actual),'unexpected_source_ids':len(actual - (expected | extra)),'passed':ok})
        passed = passed and ok
    # Check that each duplicate identifier maps to the cleaner's stated survivor
    patient_ids = dict(connection.execute("SELECT source_local_id, integrated_id FROM IdentifierMap WHERE source_system_id=? AND entity_type='Patient'",(source_id,)))
    for row in aliases.to_dict('records'):
        passed = passed and patient_ids.get(row['original_pat_no']) == patient_ids.get(row['surviving_pat_no'])
    counts = pd.DataFrame(checks)
    counts.to_csv(results / 'record_counts.csv',index=False)
    print("\nSource C record counts:")
    print(counts.to_string(index=False))
    foreign_keys = pd.read_sql_query('PRAGMA foreign_key_check',connection)
    foreign_keys.to_csv(results / 'foreign_key_violations.csv',index=False)
    passed = passed and foreign_keys.empty
    print("\nForeign key violations:", len(foreign_keys))
    # Display and save the SQLite integrity result for every source
    integrity = pd.read_sql_query('PRAGMA integrity_check', connection)
    integrity.to_csv(results / 'database_integrity.csv', index=False)
    integrity_passed = integrity.iloc[:, 0].tolist() == ['ok']
    print("Database integrity:", "PASS" if integrity_passed else "FAIL")
    passed = passed and integrity_passed
    # Run the common clinical queries against all imported sources together
    statements = (PROJECT_FOLDER / 'validation/validation.sql').read_text().split(';')
    clinical = []
    for number, statement in enumerate(statements,1):
        if not statement.strip():
            continue
        frame = pd.read_sql_query(statement,connection)
        frame.to_csv(results / ('check_' + str(number) + '.csv'),index=False)
        clinical.append({'check':number,'problem_rows':len(frame),'passed':frame.empty})
        print("Clinical check", number, "| problem rows:", len(frame),
              "|", "PASS" if frame.empty else "FAIL")
        passed = passed and frame.empty
    pd.DataFrame(clinical).to_csv(results / 'clinical_summary.csv',index=False)
    passed = passed and len(clinical) == 10
    if len(clinical) != 10:
        print("Expected exactly ten validation queries in validation.sql")
    print('\nSource C validation:', 'PASS' if passed else 'FAIL')
    if not passed:
        print("Some checks failed. Review the saved results.")
    return passed
# 12. Load Source C as one transaction
def main():
    database = PROJECT_FOLDER / 'hospital_integrated.db'
    if not database.is_file():
        raise SystemExit('Run setup_database.py first')
    source_data, aliases = prepare_source_c()
    connection = sqlite3.connect(str(database))
    connection.execute('PRAGMA foreign_keys = ON')
    try:
        connection.execute('BEGIN IMMEDIATE')
        source = connection.execute(
            'SELECT source_system_id FROM SourceSystem WHERE source_code = ?', ('C',)
        ).fetchone()
        if source is None:
            raise ValueError('Source C is not registered')
        source_id = source[0]
        existing = connection.execute(
            'SELECT COUNT(*) FROM IdentifierMap WHERE source_system_id = ?', (source_id,)
        ).fetchone()[0]
        if existing:
            # Validate the existing import without appending it again
            if not validate_source_c(connection, source_data, aliases):
                raise ValueError('Existing Source C import is incomplete or invalid')
            print('Source C already exists - no records inserted')
            print('Changed source values require a deliberate rebuild, not another append')
        else:
            # Insert parents before the records that refer to them
            load_parents(connection, source_id, source_data)
            load_patient_aliases(connection, source_id, aliases)
            load_admissions(connection, source_id, source_data)
            load_examinations(connection, source_id, source_data)
            load_diagnoses_discharges(connection, source_id, source_data)
            load_triage_stays(connection, source_id, source_data)
            load_notes_procedures(connection, source_id, source_data)
            if not validate_source_c(connection, source_data, aliases):
                raise ValueError('Validation failed - no Source C records were saved')
            print('Source C import complete')
        connection.commit()
    except Exception:
        # Undo this source's entire import if any insertion or check fails
        connection.rollback()
        print('Import stopped - this attempt was rolled back')
        raise
    finally:
        connection.close()

if __name__ == '__main__':
    main()
