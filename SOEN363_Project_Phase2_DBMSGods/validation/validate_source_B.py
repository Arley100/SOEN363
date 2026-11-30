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
    ('unit_stays','unit_type'): {'Ward':'General Ward','Emergency Dept':'ED','ICU':'ICU','CCU':'CCU','MICU':'ICU','SICU':'ICU'},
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
# Run the script and handle database errors
def main():
    data, aliases = prepare_source_b()
    database = PROJECT_FOLDER / 'hospital_integrated.db'
    if not database.is_file():
        raise SystemExit('Run setup and import first')
    connection = sqlite3.connect(str(database))
    try:
        passed = validate_source_b(connection,data,aliases)
    finally:
        connection.close()
    if not passed:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
