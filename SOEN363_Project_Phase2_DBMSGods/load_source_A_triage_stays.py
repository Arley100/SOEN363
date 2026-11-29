import json
import os
import sqlite3
import pandas as pd

# 1. Read Source A's triage assessments and unit stays
with open(
    "sources/source_A/cleaned/source_A.json",
    "r",
    encoding="utf-8"
) as file:
    source_data = json.load(file)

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
          AND entity_type IN ('TriageAssessments', 'UnitStays');
    """, (source_id,)).fetchone()[0]

    if existing > 0:
        print("Source A triage or unit stay mappings already exist.")
        print("No changes made.")

    else:
        # 3. Build lookup dictionaries for admissions and staff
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

        # 4. Select the columns required by our SQL tables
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

        # 5. Insert this batch in one transaction
        connection.execute("BEGIN;")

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
            connection.execute("""
                INSERT INTO IdentifierMap (
                    entity_type, source_system_id, source_local_id,
                    integrated_id, match_method
                )
                VALUES (?, ?, ?, ?, ?);
            """, (
                "TriageAssessments",
                source_id,
                row["source_local_id"],
                str(integrated_id),
                "new"
            ))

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
            connection.execute("""
                INSERT INTO IdentifierMap (
                    entity_type, source_system_id, source_local_id,
                    integrated_id, match_method
                )
                VALUES (?, ?, ?, ?, ?);
            """, (
                "UnitStays",
                source_id,
                row["source_local_id"],
                str(integrated_id),
                "new"
            ))

        connection.commit()
        print("Source A triage assessments and unit stays imported successfully.")

    # 6. Print the mapping count for each entity in this batch
    for row in connection.execute("""
        SELECT entity_type, COUNT(*) AS mapped_records
        FROM IdentifierMap
        WHERE source_system_id = ?
          AND entity_type IN ('TriageAssessments', 'UnitStays')
        GROUP BY entity_type
        ORDER BY entity_type;
    """, (source_id,)):
        print(row)

    # Check for references to missing database records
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