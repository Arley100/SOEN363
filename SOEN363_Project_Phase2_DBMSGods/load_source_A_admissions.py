import json
import os
import sqlite3
import pandas as pd

# 1. Read Source A's cleaned admissions
with open(
    "sources/source_A/cleaned/source_A.json",
    "r",
    encoding="utf-8"
) as file:
    source_data = json.load(file)

admissions = pd.DataFrame(source_data["entities"]["admissions"])

# Validate and format the timestamps already stored in UTC
admissions["admission_datetime"] = pd.to_datetime(
    admissions["admission_datetime"],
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

    # Check whether these admissions were already imported
    existing = connection.execute("""
        SELECT COUNT(*)
        FROM IdentifierMap
        WHERE source_system_id = ?
          AND entity_type = 'Admission';
    """, (source_id,)).fetchone()[0]

    if existing > 0:
        print("Source A admission mappings already exist. No changes made.")

    else:
        # 3. Build lookup dictionaries from the saved mappings
        patient_ids = {}
        staff_ids = {}

        # Match each original patient ID with its integrated ID
        for local_id, integrated_id in connection.execute("""
            SELECT source_local_id, integrated_id
            FROM IdentifierMap
            WHERE source_system_id = ?
              AND entity_type = 'Patient';
        """, (source_id,)):
            patient_ids[local_id] = int(integrated_id)

        # Match each original staff ID with its integrated ID
        for local_id, integrated_id in connection.execute("""
            SELECT source_local_id, integrated_id
            FROM IdentifierMap
            WHERE source_system_id = ?
              AND entity_type = 'Staff';
        """, (source_id,)):
            staff_ids[local_id] = int(integrated_id)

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

        # 4. Select the columns needed by the Admission table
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

        # 5. Insert admissions and mappings in one transaction
        connection.execute("BEGIN;")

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
            connection.execute("""
                INSERT INTO IdentifierMap (
                    entity_type,
                    source_system_id,
                    source_local_id,
                    integrated_id,
                    match_method
                )
                VALUES (?, ?, ?, ?, ?);
            """, (
                "Admission",
                source_id,
                row["source_local_id"],
                str(integrated_id),
                "new"
            ))

        connection.commit()
        print("Source A admissions imported successfully.")

    # 6. Count Source A's admission mappings
    count = connection.execute("""
        SELECT COUNT(*)
        FROM IdentifierMap
        WHERE source_system_id = ?
          AND entity_type = 'Admission';
    """, (source_id,)).fetchone()[0]

    print("Source A admissions:", count)

    # Check whether any foreign keys reference missing records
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