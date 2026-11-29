from pathlib import Path
import pandas as pd

PROJECT_FOLDER = Path(__file__).resolve().parents[1]
source = PROJECT_FOLDER / 'sources/source_B/out/clean'
results = PROJECT_FOLDER / 'validation_results/source_B'
results.mkdir(parents=True, exist_ok=True)
profiles = []
# Inspect every accepted CSV entity before integration
for entity in ['patients','staff','admissions','triage','unit_stays','diagnoses','discharges']:
    frame = pd.read_csv(source / (entity + '.csv'), dtype=str, keep_default_na=False)
    print(entity, '| records:',len(frame),'| duplicate IDs:',frame['source_id'].duplicated().sum())
    # Count missing cells and show the source column names without changing the CSV
    for column in frame.columns:
        profiles.append({'entity':entity,'column':column,'input_type':str(frame[column].dtype),'missing_values':frame[column].eq('').sum(),'distinct_values':frame[column].nunique()})
pd.DataFrame(profiles).to_csv(results / 'input_profile.csv',index=False)
