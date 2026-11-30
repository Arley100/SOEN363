from pathlib import Path
import json
import os
import sqlite3
import pandas as pd

# Find the project folder from this script's location
PROJECT_FOLDER = Path(__file__).resolve().parents[1]

FIELDS = {
    'patients': {'pat_no':'patient_id','given_name':'first_name','family_name':'last_name','birth_date':'date_of_birth','sex':'gender','addr':'address','phone':'phone_number','kin_name':'emergency_contact_name','kin_phone':'emergency_contact_phone','life_flag':'life_status'},
    'staff': {'staff_code':'staff_id','given_name':'first_name','family_name':'last_name'},
    'admissions': {'adm_no':'admission_id','pat_no':'patient_id','adm_ts':'admission_datetime','adm_category':'admission_type','arrival_source':'admission_source','visit_reason':'reason_for_visit','insurer':'insurance_info','adm_state':'admission_status'},
    'triage': {'triage_no':'triage_id','adm_no':'admission_id','nurse_code':'nurse_id','triage_ts':'assessment_datetime','bp':'blood_pressure','pulse':'heart_rate','resp_rate':'respiratory_rate','temp_c':'body_temperature','spo2':'oxygen_saturation','pain_0_10':'pain_level','symptoms':'reported_symptoms','allergies':'known_allergies','current_meds':'current_medications','priority':'triage_priority_level'},
    'unit_stays': {'stay_no':'stay_id','adm_no':'admission_id','physician_code':'attending_staff_id','unit':'unit_type','ward':'ward_name','room':'room_number','bed':'bed_number','in_ts':'entry_datetime','out_ts':'exit_datetime','move_reason':'transfer_reason'},
    'diagnoses': {'dx_no':'diagnosis_id','adm_no':'admission_id','icd9':'icd9_code','physician_code':'diagnosing_doctor_id','dx_ts':'diagnosis_datetime','dx_kind':'diagnosis_type'},
    'discharges': {'dis_no':'discharge_id','adm_no':'admission_id','physician_code':'discharging_physician_id','dis_ts':'discharge_datetime','destination':'discharge_destination','condition_text':'condition_at_discharge','discharge_meds':'prescribed_medications','instructions':'followup_instructions','appointments':'followup_appointments'}
}

TIMES = {'admissions':['admission_datetime'],'triage':['assessment_datetime'],'unit_stays':['entry_datetime','exit_datetime'],'diagnoses':['diagnosis_datetime'],'discharges':['discharge_datetime']}

CATEGORIES = {
    ('patients','life_status'): {'ALIVE':'Alive','DECEASED':'Deceased'},
    ('admissions','admission_type'): {'ER':'Emergency','Urgent Care':'Urgent','Planned':'Elective','Day Case':'Outpatient'},
    ('admissions','admission_status'): {'Discharged':'Completed','Died':'Completed','Open':'Active'},
    ('diagnoses','diagnosis_type'): {'Principal':'Primary','Secondary':'Secondary'},
    ('unit_stays','unit_type'): {'Ward':'General Ward','Emergency Dept':'ED','ICU':'ICU','CCU':'CCU','MICU':'MICU','SICU':'SICU'},
    ('triage','triage_priority_level'): {'GREEN':'Low','YELLOW':'Medium','ORANGE':'High','RED':'Emergency'}
}
# Read and standardize the cleaned CSV exports
def prepare_source_b():
    folder = PROJECT_FOLDER / 'sources/source_B/out/clean'
    results = PROJECT_FOLDER / 'validation_results/source_B'
    results.mkdir(parents=True, exist_ok=True)
    frames = {}
    quarantine = []
    input_counts = {}

    # Preserve each rejected row and its original source ID with a reason
    def reject(entity, mask, reason):
        frame = frames[entity]
        for row in frame.loc[mask].to_dict('records'):
            quarantine.append({'entity':entity,'source_local_id':row['source_local_id'],'reason':reason,'record':json.dumps(row, default=str)})
        frames[entity] = frame.loc[~mask].copy()

    # Read identifiers as strings so numeric-looking codes retain their original form
    for entity, columns in FIELDS.items():
        frame = pd.read_csv(folder / (entity + '.csv'), dtype=str, keep_default_na=False)
        input_counts[entity] = len(frame)
        # Keep blank cells missing instead of copying a preceding value
        frame = frame.where(frame.ne(''), None).rename(columns=columns)
        frame['source_local_id'] = frame['source_id']
        frames[entity] = frame
        if not frame['continent'].eq('North America').all():
            raise ValueError('Unexpected continent in ' + entity)
        reject(entity, frame['source_local_id'].isna(), 'Missing source identifier')
        frame = frames[entity]
        reject(entity, frame['source_local_id'].duplicated(keep=False), 'Conflicting source identifier')

    # Map source categories to the common values and reject unknown labels
    for (entity, column), mapping in CATEGORIES.items():
        frame = frames[entity]
        reject(entity, ~frame[column].isin(mapping), 'Unknown category in ' + column)
        frames[entity][column] = frames[entity][column].map(mapping)

    # The supplied cleaner documents fixed EST at UTC-5, including its stripped suffix assumption
    # Add five hours exactly once and keep optional unit exit timestamps empty
    for entity, columns in TIMES.items():
        for column in columns:
            frame = frames[entity]
            parsed = pd.to_datetime(frame[column], format='%Y-%m-%d %H:%M', errors='coerce')
            invalid = parsed.isna() & frame[column].notna()
            if column != 'exit_datetime':
                invalid = invalid | frame[column].isna()
            reject(entity, invalid, 'Invalid or missing timestamp in ' + column)
            parsed = pd.to_datetime(frames[entity][column], format='%Y-%m-%d %H:%M', errors='raise')
            frames[entity][column] = (parsed + pd.Timedelta(hours=5)).dt.strftime('%Y-%m-%d %H:%M:%S')

    # Preserve missing clinical facts rather than deriving them from unrelated fields
    frames['patients']['date_of_death'] = None
    frames['admissions']['admitting_professional_id'] = None
    frames['admissions']['current_condition'] = None
    frames['patients']['date_of_birth'] = pd.to_datetime(frames['patients']['date_of_birth'], format='%Y-%m-%d', errors='raise').dt.strftime('%Y-%m-%d')

    # Convert vital signs to numeric values while retaining missing optional readings
    for column in ['heart_rate','respiratory_rate','body_temperature','oxygen_saturation','pain_level']:
        frame = frames['triage']
        values = pd.to_numeric(frame[column], errors='coerce')
        reject('triage', frame[column].notna() & values.isna(), 'Invalid numeric value in ' + column)
        frames['triage'][column] = pd.to_numeric(frames['triage'][column], errors='raise')

    # Read official dictionary titles from the CMS reference already supplied with Source C
    reference = PROJECT_FOLDER / 'sources/source_C/reference/icd9_cms_v32'
    titles = {}
    # Build a title lookup from each official reference file
    for kind in ['SHORT','LONG']:
        entries = {}
        with open(reference / ('CMS32_DESC_' + kind + '_DX.txt'), encoding='cp1252') as file:
            for line in file:
                parts = line.strip().split(None, 1)
                if len(parts) == 2:
                    entries[parts[0]] = parts[1]
        titles[kind] = entries
    codes = frames['diagnoses']['icd9_code'].str.replace('.', '', regex=False)
    reject('diagnoses', ~codes.isin(titles['LONG']) | ~codes.isin(titles['SHORT']), 'Code absent from CMS version 32')

    # Keep the cleaner's explicit patient aliases for traceability
    aliases = pd.read_csv(folder / 'entity_id_map.csv', dtype=str, keep_default_na=False)
    survivors = dict(zip(aliases['original_pat_no'], aliases['surviving_pat_no']))
    frames['admissions']['patient_id'] = frames['admissions']['patient_id'].map(lambda value: survivors.get(value, value))
    reject('admissions', ~frames['admissions']['patient_id'].isin(frames['patients']['patient_id']), 'Patient not accepted')

    # Reject child rows whose admission or staff reference cannot be resolved
    staff_fields = {'triage':'nurse_id','unit_stays':'attending_staff_id','diagnoses':'diagnosing_doctor_id','discharges':'discharging_physician_id'}
    for entity, staff_column in staff_fields.items():
        frame = frames[entity]
        reject(entity, ~frame['admission_id'].isin(frames['admissions']['admission_id']) | ~frame[staff_column].isin(frames['staff']['staff_id']), 'Missing accepted admission or staff')

    # A discharge must occur after admission and agree with its completion status
    starts = frames['admissions'].set_index('admission_id')['admission_datetime']
    status = frames['admissions'].set_index('admission_id')['admission_status']
    discharges = frames['discharges']
    reject('discharges', (discharges['discharge_datetime'] <= discharges['admission_id'].map(starts)) | discharges['admission_id'].map(status).ne('Completed') | discharges['admission_id'].duplicated(keep=False), 'Invalid discharge chronology, status or duplicate admission')

    # Quarantine incomplete completed admissions rather than inventing discharge or diagnosis data
    admissions = frames['admissions']
    primary_ids = frames['diagnoses'].loc[frames['diagnoses']['diagnosis_type'].eq('Primary'), 'admission_id']
    missing = admissions['admission_status'].eq('Completed') & (~admissions['admission_id'].isin(primary_ids) | ~admissions['admission_id'].isin(frames['discharges']['admission_id']))
    reject('admissions', missing, 'Completed admission lacks an accepted primary diagnosis or discharge')
    # Remove remaining children of admissions excluded in the previous step
    for entity in staff_fields:
        reject(entity, ~frames[entity]['admission_id'].isin(frames['admissions']['admission_id']), 'Admission quarantined during integration')

    # Unit stays must fall within the retained admission period
    stays = frames['unit_stays']
    ends = frames['discharges'].set_index('admission_id')['discharge_datetime']
    upper = stays['admission_id'].map(ends)
    invalid = (stays['entry_datetime'] < stays['admission_id'].map(starts)) | (stays['exit_datetime'].notna() & (stays['exit_datetime'] <= stays['entry_datetime']))
    invalid = invalid | (upper.notna() & ((stays['entry_datetime'] > upper) | (stays['exit_datetime'].notna() & (stays['exit_datetime'] > upper))))
    reject('unit_stays', invalid, 'Unit stay outside admission period or exit not after entry')

    # Add only the reference codes used by retained diagnoses
    dictionary = []
    for code in sorted(frames['diagnoses']['icd9_code'].unique()):
        key = code.replace('.', '')
        dictionary.append({'source_local_id':code,'icd9_code':code,'short_description':titles['SHORT'][key],'long_description':titles['LONG'][key],'disease_category':None})
    entities = {}
    # Convert each accepted table to records and retain SQL NULL values
    for entity, frame in frames.items():
        entities[entity] = frame.astype(object).where(pd.notna(frame), None).to_dict('records')
    entities['icd9'] = dictionary
    kept = set(frames['patients']['patient_id'])
    aliases = aliases.loc[aliases['surviving_pat_no'].isin(kept) & aliases['original_pat_no'].ne(aliases['surviving_pat_no'])]
    pd.DataFrame(quarantine, columns=['entity','source_local_id','reason','record']).to_csv(results / 'integration_quarantine.csv', index=False)
    summary = []
    # Account for every cleaned input row as accepted or quarantined
    for entity in FIELDS:
        rejected = sum(row['entity'] == entity for row in quarantine)
        summary.append({'entity':entity,'input_records':input_counts[entity],'accepted_records':len(entities[entity]),'quarantined_records':rejected,'reconciled':input_counts[entity] == len(entities[entity]) + rejected})
    pd.DataFrame(summary).to_csv(results / 'integration_counts.csv', index=False)
    return {'entities':entities}, aliases
TABLES = [
    ('patients','Patient','Patients','patient_id'),
    ('staff','Staff','Staff','staff_id'),
    ('icd9','ICD9_Dictionary','ICD9_Dictionary','icd9_code'),
    ('admissions','Admission','Admission','admission_id'),
    ('triage','TriageAssessments','TriageAssessments','triage_id'),
    ('unit_stays','UnitStays','UnitStays','stay_id'),
    ('diagnoses','Diagnosis','Diagnosis','diagnosis_id'),
    ('discharges','DischargeRecords','DischargeRecords','discharge_id')
]
# Validate Source B and the shared database
def validate_source_b(connection, source_data, aliases):
    results = PROJECT_FOLDER / 'validation_results/source_B'
    source_id = connection.execute("SELECT source_system_id FROM SourceSystem WHERE source_code='B'").fetchone()[0]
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
    print("\nSource B record counts:")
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
    # Run the common clinical queries against the shared database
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
    print('\nSource B validation:', 'PASS' if passed else 'FAIL')
    if not passed:
        print("Some checks failed. Review the saved results.")
    return passed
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

    # Leave disease_category empty because Source A does not provide it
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
# Run the script and handle database errors
def main():
    data, aliases = prepare_source_b()
    database = PROJECT_FOLDER / 'hospital_integrated.db'
    if not database.is_file():
        raise SystemExit('Run setup_database.py first')
    connection = sqlite3.connect(str(database))
    connection.execute('PRAGMA foreign_keys = ON')
    try:
        # Keep records, shared codes and mappings in one transaction
        connection.execute('BEGIN IMMEDIATE')
        source_id = connection.execute("SELECT source_system_id FROM SourceSystem WHERE source_code='B'").fetchone()[0]
        existing = connection.execute('SELECT COUNT(*) FROM IdentifierMap WHERE source_system_id=?',(source_id,)).fetchone()[0]
        if not existing:
            load_parents(connection,source_id,data)
            # Preserve the original identifiers merged by the supplied cleaner
            patient_ids = read_ids(connection,source_id,'Patient')
            for row in aliases.to_dict('records'):
                save_mapping(connection,source_id,'Patient',row['original_pat_no'],patient_ids[row['surviving_pat_no']],'source_patient_merge')
            load_admissions(connection,source_id,data)
            load_diagnoses_discharges(connection,source_id,data)
            load_triage_stays(connection,source_id,data)
        if not validate_source_b(connection,data,aliases):
            raise ValueError('Source B validation failed')
        connection.commit()
        print('Source B already exists - no records inserted' if existing else 'Source B import complete')
    except Exception:
        connection.rollback()
        print('Import stopped - this attempt was rolled back')
        raise
    finally:
        connection.close()

if __name__ == '__main__':
    main()
