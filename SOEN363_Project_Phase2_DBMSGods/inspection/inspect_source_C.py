from pathlib import Path
import pandas as pd

# 1. Locate the cleaned export and the inspection results
PROJECT_FOLDER = Path(__file__).resolve().parents[1]
source = PROJECT_FOLDER / 'sources/source_C/source_xml/out/clean'
results = PROJECT_FOLDER / 'validation_results/source_C'
results.mkdir(parents=True, exist_ok=True)
profiles = []
counts = []
print('Source: C | Continent: Africa | Cleaned timezone: SAST (UTC+02:00)')

# 2. Inspect each cleaned entity without modifying the source files
for entity in ['patients', 'staff', 'admissions', 'triage', 'unit_stays',
               'diagnostic_requests', 'imaging', 'procedures', 'diagnoses',
               'clinical_notes', 'discharges']:
    frame = pd.read_csv(source / (entity + '.csv'), dtype=str, keep_default_na=False)
    missing = int(frame['source_id'].eq('').sum())
    duplicates = int(frame['source_id'].duplicated().sum())
    counts.append({'entity':entity, 'records':len(frame), 'missing_ids':missing, 'duplicate_ids':duplicates})
    print(entity, '| records:', len(frame), '| missing IDs:', missing, '| duplicate IDs:', duplicates)
    for column in frame.columns:
        profiles.append({'entity':entity, 'column':column, 'input_type':str(frame[column].dtype),
                         'missing_values':frame[column].eq('').sum(), 'distinct_values':frame[column].nunique()})

# 3. Save the counts and column profiles as evidence
pd.DataFrame(counts).to_csv(results / 'input_counts.csv', index=False)
pd.DataFrame(profiles).to_csv(results / 'input_profile.csv', index=False)
