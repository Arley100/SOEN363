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

# 3. Validate counts, mappings and clinical relationships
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
# 4. Validate the existing database without inserting records
def main():
    database = PROJECT_FOLDER / 'hospital_integrated.db'
    if not database.is_file():
        raise SystemExit('Run setup and import first')
    source_data, aliases = prepare_source_c()
    connection = sqlite3.connect(str(database))
    try:
        passed = validate_source_c(connection, source_data, aliases)
    finally:
        connection.close()
    if not passed:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
