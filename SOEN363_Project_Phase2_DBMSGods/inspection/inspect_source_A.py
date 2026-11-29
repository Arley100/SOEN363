from pathlib import Path
PROJECT_FOLDER = Path(__file__).resolve().parents[1]
import os
import json
import pandas as pd

os.chdir(PROJECT_FOLDER)

# 1. Read Source A's cleaned export.
with open(
    "sources/source_A/cleaned/source_A.json",
    "r",
    encoding="utf-8"
) as file:
    source_data = json.load(file)

# 2. Display the source information.
source = source_data["source"]

print("Source:", source["code"])
print("Continent:", source["continent"])
print("Hospital:", source["hospital"])
print("Cleaned timezone:", source["cleaned_timestamp_zone"])

# 3. Convert each group of records into a DataFrame.
tables = {}

for entity_name, records in source_data["entities"].items():
    tables[entity_name] = pd.DataFrame(records)

# 4. Count records and check their original identifiers.
print("\nRecord counts and identifier checks:")

total_records = 0

for entity_name, df in tables.items():
    record_count = df.shape[0]
    total_records += record_count

    missing_ids = df["source_local_id"].isna().sum()
    blank_ids = df["source_local_id"].astype(str).str.strip().eq("").sum()
    duplicate_ids = df["source_local_id"].duplicated().sum()

    print(
        entity_name,
        "| records:", record_count,
        "| missing IDs:", missing_ids + blank_ids,
        "| duplicate IDs:", duplicate_ids
    )

print("\nTotal records:", total_records)

# 5. Inspect the patient records.
patients = tables["patients"]

print("\nPatient columns:")
print(patients.columns.tolist())

print("\nFirst five patients:")
print(
    patients[
        ["patient_id", "first_name", "last_name", "date_of_birth"]
    ].head()
)

print("\nPatient column types and non-null counts:")
patients.info()

# 6. Inspect the admission categories we must map.
admissions = tables["admissions"]

print("\nAdmission types:")
print(admissions["admission_type"].value_counts(dropna=False))

print("\nAdmission statuses:")
print(admissions["admission_status"].value_counts(dropna=False))