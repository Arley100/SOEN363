import json
import os
import sqlite3
import pandas as pd

# 1. Read Source A's diagnoses and discharge records
with open(
    "sources/source_A/cleaned/source_A.json",
    "r",
    encoding="utf-8"
) as file:
    source_data = json.load(file)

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

# 2. Open the existing database
if not os.path.isfile("hospital_integrated.db"):
    raise SystemExit("Run setup_database.py first.")

connection = sqlite3.connect("hospital_integrated.db")
connection.execute("PRAGMA foreign_keys = ON;")

try:
    # Find Source A's database ID
    source = connection.execute("""
        SELECT source_system_id
        FROM SourceSystem
        WHERE source_code = ?;
    """, ("A",)).fetchone()

    if source is None:
        raise ValueError("Source A is not registered.")

    source_id = source[0]

    # Avoid importing this batch again
    existing = connection.execute("""
        SELECT COUNT(*)
        FROM IdentifierMap
        WHERE source_system_id = ?
          AND entity_type IN ('Diagnosis', 'DischargeRecords');
    """, (source_id,)).fetchone()[0]

    if existing > 0:
        print("Source A diagnosis or discharge mappings already exist.")
        print("No changes made.")

    else:
        # 3. Build the admission and staff lookup dictionaries
        admission_ids = {}
        staff_ids = {}

        # Match each original admission ID with its integrated ID
        for local_id, integrated_id in connection.execute("""
            SELECT source_local_id, integrated_id
            FROM IdentifierMap
            WHERE source_system_id = ?
              AND entity_type = 'Admission';
        """, (source_id,)):
            admission_ids[local_id] = int(integrated_id)

        # Match each original staff ID with its integrated ID
        for local_id, integrated_id in connection.execute("""
            SELECT source_local_id, integrated_id
            FROM IdentifierMap
            WHERE source_system_id = ?
              AND entity_type = 'Staff';
        """, (source_id,)):
            staff_ids[local_id] = int(integrated_id)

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

        # 4. Check that each diagnosis uses a code in the dictionary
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

        # 5. Insert diagnoses and discharges in one transaction
        connection.execute("BEGIN;")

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
            connection.execute("""
                INSERT INTO IdentifierMap (
                    entity_type, source_system_id, source_local_id,
                    integrated_id, match_method
                )
                VALUES (?, ?, ?, ?, ?);
            """, (
                "Diagnosis",
                source_id,
                row["source_local_id"],
                str(integrated_id),
                "new"
            ))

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
            connection.execute("""
                INSERT INTO IdentifierMap (
                    entity_type, source_system_id, source_local_id,
                    integrated_id, match_method
                )
                VALUES (?, ?, ?, ?, ?);
            """, (
                "DischargeRecords",
                source_id,
                row["source_local_id"],
                str(integrated_id),
                "new"
            ))

        connection.commit()
        print("Source A diagnoses and discharges imported successfully.")

    # 6. Print the mapping count for each entity in this batch
    for row in connection.execute("""
        SELECT entity_type, COUNT(*) AS mapped_records
        FROM IdentifierMap
        WHERE source_system_id = ?
          AND entity_type IN ('Diagnosis', 'DischargeRecords')
        GROUP BY entity_type
        ORDER BY entity_type;
    """, (source_id,)):
        print(row)

    # Check for references to missing records
    violations = connection.execute(
        "PRAGMA foreign_key_check;"
    ).fetchall()

    print("Foreign key violations:", violations)

except Exception:
    # Undo uncommitted inserts if an error occurs
    connection.rollback()
    print("Import stopped. Changes from this attempt were rolled back.")
    raise

finally:
    connection.close()