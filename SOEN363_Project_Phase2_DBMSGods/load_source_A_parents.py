import json
import os
import sqlite3
import pandas as pd

# 1. Read Source A's cleaned records
with open(
    "sources/source_A/cleaned/source_A.json",
    "r",
    encoding="utf-8"
) as file:
    source_data = json.load(file)

# Create a DataFrame for each parent table
patients = pd.DataFrame(source_data["entities"]["patients"])
staff = pd.DataFrame(source_data["entities"]["staff"])
icd9 = pd.DataFrame(source_data["entities"]["icd9"])

# 2. Format birth dates as YYYY-MM-DD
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

# 3. List the columns needed for each SQL table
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

# 4. Check that the database already exists
database_name = "hospital_integrated.db"

if not os.path.isfile(database_name):
    raise SystemExit("Run setup_database.py first.")

# Open the database and enable foreign key checks
connection = sqlite3.connect(database_name)
connection.execute("PRAGMA foreign_keys = ON;")

try:
    # Find Source A's database ID
    source = connection.execute("""
        SELECT source_system_id
        FROM SourceSystem
        WHERE source_code = ?;
    """, ("A",)).fetchone()

    if source is None:
        raise ValueError("Source A is not registered in SourceSystem.")

    source_id = source[0]

    # Check whether Source A's parent records were already imported
    existing = connection.execute("""
        SELECT COUNT(*)
        FROM IdentifierMap
        WHERE source_system_id = ?
          AND entity_type IN (
              'Patient', 'Staff', 'ICD9_Dictionary'
          );
    """, (source_id,)).fetchone()[0]

    if existing > 0:
        print("Source A parent mappings already exist. No changes made.")

    else:
        # 5. Start one transaction for all parent records and mappings
        connection.execute("BEGIN;")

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
            connection.execute("""
                INSERT INTO IdentifierMap (
                    entity_type, source_system_id, source_local_id,
                    integrated_id, match_method
                )
                VALUES (?, ?, ?, ?, ?);
            """, (
                "Patient",
                source_id,
                row["source_local_id"],
                str(integrated_id),
                "new"
            ))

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
            connection.execute("""
                INSERT INTO IdentifierMap (
                    entity_type, source_system_id, source_local_id,
                    integrated_id, match_method
                )
                VALUES (?, ?, ?, ?, ?);
            """, (
                "Staff",
                source_id,
                row["source_local_id"],
                str(integrated_id),
                "new"
            ))

        # Process one ICD-9 dictionary entry at a time
        for row in icd9.to_dict("records"):

            # Collect the entry's values in the same order as the SQL columns
            values = [row[column] for column in icd9_columns]

            # Insert the entry using its standardized code as the primary key
            connection.execute("""
                INSERT INTO ICD9_Dictionary (
                    icd9_code, short_description,
                    long_description, disease_category
                )
                VALUES (?, ?, ?, ?);
            """, values)

            # Link the original code to the standardized code
            connection.execute("""
                INSERT INTO IdentifierMap (
                    entity_type, source_system_id, source_local_id,
                    integrated_id, match_method
                )
                VALUES (?, ?, ?, ?, ?);
            """, (
                "ICD9_Dictionary",
                source_id,
                row["source_local_id"],
                row["icd9_code"],
                "code_standardization"
            ))

        # Save the records and mappings after all inserts succeed
        connection.commit()
        print("Source A parent records imported successfully.")

    # 6. Print the number of Source A mappings for each parent entity
    for row in connection.execute("""
        SELECT entity_type, COUNT(*) AS mapped_records
        FROM IdentifierMap
        WHERE source_system_id = ?
          AND entity_type IN (
              'Patient', 'Staff', 'ICD9_Dictionary'
          )
        GROUP BY entity_type
        ORDER BY entity_type;
    """, (source_id,)):
        print(row)

except Exception:
    # Undo uncommitted inserts if an error occurs
    connection.rollback()
    print("Import stopped. Changes from this attempt were rolled back.")
    raise

finally:
    # Close the connection whether the import succeeds or fails
    connection.close()