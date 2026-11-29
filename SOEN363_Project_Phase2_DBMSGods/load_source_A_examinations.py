import json
import os
import sqlite3
import pandas as pd

# 1. Read Source A's orders and examinations
with open(
    "sources/source_A/cleaned/source_A.json",
    "r",
    encoding="utf-8"
) as file:
    source_data = json.load(file)

orders = pd.DataFrame(source_data["entities"]["orders"])
exams = pd.DataFrame(source_data["entities"]["exams"])

# Validate the timestamps already stored in UTC
orders["requested_date_time"] = pd.to_datetime(
    orders["requested_date_time"],
    format="%Y-%m-%d %H:%M:%S",
    errors="raise"
).dt.strftime("%Y-%m-%d %H:%M:%S")

exams["examined_datetime"] = pd.to_datetime(
    exams["examined_datetime"],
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

    # Avoid importing the same orders and examinations again
    existing = connection.execute("""
        SELECT COUNT(*)
        FROM IdentifierMap
        WHERE source_system_id = ?
          AND entity_type IN (
              'DiagnosticOrder', 'RadiologyExamination'
          );
    """, (source_id,)).fetchone()[0]

    if existing > 0:
        print("Source A examination mappings already exist. No changes made.")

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

        # Replace the source references with integrated references
        orders["admission_id"] = orders["admission_id"].map(admission_ids)
        orders["ordering_doctor_id"] = orders["ordering_doctor_id"].map(
            staff_ids
        )
        exams["technician_id"] = exams["technician_id"].map(staff_ids)

        # All these references are required by our schema
        if orders[["admission_id", "ordering_doctor_id"]].isna().any().any():
            raise ValueError("An order has no admission or doctor mapping.")

        if exams["technician_id"].isna().any():
            raise ValueError("An examination has no technician mapping.")

        # Replace missing optional values with None for SQL NULL
        orders = orders.astype(object).where(pd.notna(orders), None)
        exams = exams.astype(object).where(pd.notna(exams), None)

        # 4. Insert this batch in one transaction
        connection.execute("BEGIN;")
        order_ids = {}

        # Insert one order at a time using its mapped admission and doctor
        for row in orders.to_dict("records"):
            cursor = connection.execute("""
                INSERT INTO DiagnosticOrder (
                    admission_id,
                    ordering_doctor_id,
                    requested_date_time,
                    reason_for_examination,
                    priority,
                    order_status
                )
                VALUES (?, ?, ?, ?, ?, ?);
            """, (
                int(row["admission_id"]),
                int(row["ordering_doctor_id"]),
                row["requested_date_time"],
                row["reason_for_examination"],
                row["priority"],
                row["order_status"]
            ))

            integrated_id = cursor.lastrowid

            # Keep the new order ID for the examinations loaded next
            order_ids[row["order_id"]] = integrated_id

            # Save the original order ID and its integrated ID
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
                "DiagnosticOrder",
                source_id,
                row["source_local_id"],
                str(integrated_id),
                "new"
            ))

        # 5. Replace each examination's source order ID with its new ID
        exams["order_id"] = exams["order_id"].map(order_ids)

        if exams["order_id"].isna().any():
            raise ValueError("An examination has no diagnostic order mapping.")

        # Insert each examination into its two related SQL tables
        for row in exams.to_dict("records"):

            # Create the general examination row linked to its order
            cursor = connection.execute("""
                INSERT INTO DiagnosticExamination (
                    examination_type,
                    order_id
                )
                VALUES (?, ?);
            """, (
                "RadiologyExamination",
                int(row["order_id"])
            ))

            integrated_id = cursor.lastrowid

            # Use the same ID for the radiology details
            connection.execute("""
                INSERT INTO RadiologyExamination (
                    exam_id,
                    technician_id,
                    examined_datetime,
                    examination_type,
                    body_area,
                    exam_status,
                    image_url,
                    report
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                integrated_id,
                int(row["technician_id"]),
                row["examined_datetime"],
                row["examination_type"],
                row["body_area"],
                row["exam_status"],
                row["image_url"],
                row["report"]
            ))

            # Save one mapping for the source examination
            # Its integrated ID is shared by both examination tables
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
                "RadiologyExamination",
                source_id,
                row["source_local_id"],
                str(integrated_id),
                "new"
            ))

        connection.commit()
        print("Source A orders and examinations imported successfully.")

    # 6. Print the mapping count for each imported entity type
    for row in connection.execute("""
        SELECT entity_type, COUNT(*) AS mapped_records
        FROM IdentifierMap
        WHERE source_system_id = ?
          AND entity_type IN (
              'DiagnosticOrder', 'RadiologyExamination'
          )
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