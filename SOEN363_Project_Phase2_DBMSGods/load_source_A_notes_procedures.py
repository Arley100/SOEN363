import json
import os
import sqlite3
import pandas as pd

# 1. Read Source A's clinical notes and surgical procedures
with open(
    "sources/source_A/cleaned/source_A.json",
    "r",
    encoding="utf-8"
) as file:
    source_data = json.load(file)

notes = pd.DataFrame(source_data["entities"]["notes"])
procedures = pd.DataFrame(source_data["entities"]["procedures"])

# Validate each timestamp column while preserving UTC
for dataframe, column in [
    (notes, "creation_datetime"),
    (procedures, "procedure_date_time")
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
          AND entity_type IN ('ClinicalNote', 'SurgicalProcedures');
    """, (source_id,)).fetchone()[0]

    if existing > 0:
        print("Source A note or procedure mappings already exist.")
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

        # Replace source references with integrated references
        notes["admission_id"] = notes["admission_id"].map(admission_ids)
        notes["author_staff_id"] = notes["author_staff_id"].map(staff_ids)

        procedures["admission_id"] = procedures["admission_id"].map(
            admission_ids
        )

        # Stop if a required reference has no mapping
        if notes[
            ["admission_id", "author_staff_id"]
        ].isna().any().any():
            raise ValueError("A clinical note has no admission or author mapping.")

        if procedures["admission_id"].isna().any():
            raise ValueError("A procedure has no admission mapping.")

        # 4. Select the columns required by our SQL tables
        note_columns = [
            "admission_id",
            "author_staff_id",
            "note_type",
            "creation_datetime",
            "note_content",
            "symptoms",
            "physical_examination",
            "initial_findings",
            "suspected_condition",
            "initial_treatment_plan",
            "planned_examinations"
        ]

        procedure_columns = [
            "admission_id",
            "procedure_name",
            "procedure_date_time"
        ]

        notes = notes[["source_local_id"] + note_columns]
        procedures = procedures[["source_local_id"] + procedure_columns]

        # Replace missing optional values with None for SQL NULL
        notes = notes.astype(object).where(pd.notna(notes), None)
        procedures = procedures.astype(object).where(
            pd.notna(procedures), None
        )

        # 5. Insert this batch in one transaction
        connection.execute("BEGIN;")

        # Insert one clinical note at a time
        for row in notes.to_dict("records"):
            row["admission_id"] = int(row["admission_id"])
            row["author_staff_id"] = int(row["author_staff_id"])

            # Collect the values in the same order as the SQL columns
            values = [row[column] for column in note_columns]

            cursor = connection.execute("""
                INSERT INTO ClinicalNote (
                    admission_id,
                    author_staff_id,
                    note_type,
                    creation_datetime,
                    note_content,
                    symptoms,
                    physical_examination,
                    initial_findings,
                    suspected_condition,
                    initial_treatment_plan,
                    planned_examinations
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, values)

            integrated_id = cursor.lastrowid

            # Link the original note ID to its new ID
            connection.execute("""
                INSERT INTO IdentifierMap (
                    entity_type, source_system_id, source_local_id,
                    integrated_id, match_method
                )
                VALUES (?, ?, ?, ?, ?);
            """, (
                "ClinicalNote",
                source_id,
                row["source_local_id"],
                str(integrated_id),
                "new"
            ))

        # Insert one surgical procedure at a time
        for row in procedures.to_dict("records"):
            row["admission_id"] = int(row["admission_id"])

            # Collect the values in the same order as the SQL columns
            values = [row[column] for column in procedure_columns]

            cursor = connection.execute("""
                INSERT INTO SurgicalProcedures (
                    admission_id,
                    procedure_name,
                    procedure_date_time
                )
                VALUES (?, ?, ?);
            """, values)

            integrated_id = cursor.lastrowid

            # Link the original procedure ID to its new ID
            connection.execute("""
                INSERT INTO IdentifierMap (
                    entity_type, source_system_id, source_local_id,
                    integrated_id, match_method
                )
                VALUES (?, ?, ?, ?, ?);
            """, (
                "SurgicalProcedures",
                source_id,
                row["source_local_id"],
                str(integrated_id),
                "new"
            ))

        connection.commit()
        print("Source A clinical notes and procedures imported successfully.")

    # 6. Print the mapping count for each entity in this batch
    for row in connection.execute("""
        SELECT entity_type, COUNT(*) AS mapped_records
        FROM IdentifierMap
        WHERE source_system_id = ?
          AND entity_type IN ('ClinicalNote', 'SurgicalProcedures')
        GROUP BY entity_type
        ORDER BY entity_type;
    """, (source_id,)):
        print(row)

    # Count all Source A records mapped across the import batches
    total = connection.execute("""
        SELECT COUNT(*)
        FROM IdentifierMap
        WHERE source_system_id = ?;
    """, (source_id,)).fetchone()[0]

    print("Total Source A mappings:", total)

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