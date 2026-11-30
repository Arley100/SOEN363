from pathlib import Path
import json
import os
import sqlite3
import pandas as pd

# Find the project folder from this script's location
PROJECT_FOLDER = Path(__file__).resolve().parents[1]

# Validate Source D and the shared database
def validate_source_d(connection, source_data):
    # Read the SQL checks and keep the results as evidence
    with open(os.path.join(PROJECT_FOLDER, "validation", "validation.sql"), encoding="utf-8") as file:
        validation_sql = file.read()
    result_folder = os.path.join(PROJECT_FOLDER, "validation_results", "source_D")
    os.makedirs(result_folder, exist_ok=True)
    source = connection.execute("""
        SELECT source_system_id
        FROM SourceSystem
        WHERE source_code = ?;
    """, ("D",)).fetchone()

    if source is None:
        raise ValueError("Source D is not registered.")

    source_id = source[0]
    all_passed = True
    count_results = []

    # Match each JSON entity to its mapping label, SQL table and primary key
    entities = [
        ("patients", "Patient", "Patients", "patient_id"),
        ("staff", "Staff", "Staff", "staff_id"),
        ("icd9", "ICD9_Dictionary", "ICD9_Dictionary", "icd9_code"),
        ("admissions", "Admission", "Admission", "admission_id"),
        ("triage", "TriageAssessments", "TriageAssessments", "triage_id"),
        ("unit_stays", "UnitStays", "UnitStays", "stay_id"),
        ("orders", "DiagnosticOrder", "DiagnosticOrder", "order_id"),
        ("exams", "RadiologyExamination", "RadiologyExamination", "exam_id"),
        ("procedures", "SurgicalProcedures", "SurgicalProcedures", "procedure_id"),
        ("diagnoses", "Diagnosis", "Diagnosis", "diagnosis_id"),
        ("notes", "ClinicalNote", "ClinicalNote", "note_id"),
        ("discharges", "DischargeRecords", "DischargeRecords", "discharge_id")
    ]

    # 2. Compare each source entity with its mappings and database records
    for entity, mapping_label, table, primary_key in entities:
        records = source_data["entities"][entity]
        expected_count = len(records)
        source_frame = pd.DataFrame(records)
        if source_frame.empty or "source_local_id" not in source_frame.columns:
            raise ValueError("Missing source records or IDs for " + entity)
        source_ids = source_frame["source_local_id"]
        ids_valid = (
            source_ids.notna().all()
            and not source_ids.astype(str).str.strip().eq("").any()
            and not source_ids.astype(str).duplicated().any()
        )

        expected_ids = set()

        # Collect the original IDs that should appear in IdentifierMap
        for record in records:
            expected_ids.add(str(record["source_local_id"]))

        mappings = pd.read_sql_query("""
            SELECT source_local_id, integrated_id
            FROM IdentifierMap
            WHERE source_system_id = ?
              AND entity_type = ?;
        """, connection, params=(source_id, mapping_label))

        actual_ids = set(mappings["source_local_id"].astype(str))

        missing_ids = expected_ids - actual_ids
        unexpected_ids = actual_ids - expected_ids

        # Count actual database records reached through these mappings
        # Table and column names come only from the fixed list above
        query = """
            SELECT COUNT(DISTINCT t.{}) AS stored_records
            FROM IdentifierMap m
            INNER JOIN {} t
                ON t.{} = m.integrated_id
            WHERE m.source_system_id = ?
              AND m.entity_type = ?;
        """.format(primary_key, table, primary_key)

        stored_count = connection.execute(
            query, (source_id, mapping_label)
        ).fetchone()[0]

        passed = (
            ids_valid
            and expected_count == len(mappings)
            and expected_count == stored_count
            and len(missing_ids) == 0
            and len(unexpected_ids) == 0
        )

        if not passed:
            all_passed = False

        count_results.append({
            "entity": entity,
            "accepted_records": expected_count,
            "alias_mappings": 0,
            "mapping_records": len(mappings),
            "stored_records": stored_count,
            "missing_source_ids": len(missing_ids),
            "unexpected_source_ids": len(unexpected_ids),
            "passed": passed
        })

    # Display and save the count comparison
    counts = pd.DataFrame(count_results)

    print("\nSource D record counts:")
    print(counts.to_string(index=False))

    counts.to_csv(
        result_folder + "/record_counts.csv",
        index=False
    )

    # 3. Check foreign key relationships
    foreign_keys = pd.read_sql_query(
        "PRAGMA foreign_key_check;",
        connection
    )

    foreign_keys.to_csv(
        result_folder + "/foreign_key_violations.csv",
        index=False
    )

    print("\nForeign key violations:", len(foreign_keys))

    if not foreign_keys.empty:
        all_passed = False

    # 4. Check the SQLite database structure
    integrity = pd.read_sql_query(
        "PRAGMA integrity_check;",
        connection
    )

    integrity.to_csv(
        result_folder + "/database_integrity.csv",
        index=False
    )

    integrity_passed = integrity.iloc[:, 0].tolist() == ["ok"]

    print("Database integrity:", "PASS" if integrity_passed else "FAIL")

    if not integrity_passed:
        all_passed = False

    # 5. Run each clinical validation query and save its result
    clinical_results = []
    query_number = 0

    # Each statement in our validation.sql ends with a semicolon
    for query in validation_sql.split(";"):
        if not query.strip():
            continue

        query_number += 1

        results = pd.read_sql_query(query, connection)
        passed = results.empty

        results.to_csv(
            result_folder + "/check_" + str(query_number) + ".csv",
            index=False
        )

        clinical_results.append({
            "check": query_number,
            "problem_rows": len(results),
            "passed": passed
        })

        print(
            "Clinical check",
            query_number,
            "| problem rows:",
            len(results),
            "|",
            "PASS" if passed else "FAIL"
        )

        if not passed:
            all_passed = False

    # Check that all ten validation queries were included
    if query_number != 10:
        all_passed = False
        print("Expected exactly ten validation queries in validation.sql")

    pd.DataFrame(clinical_results).to_csv(
        result_folder + "/clinical_summary.csv",
        index=False
    )

    # 6. Display the overall result
    print("\nSource D validation:", "PASS" if all_passed else "FAIL")
    if not all_passed:
        print("Some checks failed. Review the saved results.")
    return all_passed

# Run the script and handle database errors
def main():
    database = os.path.join(PROJECT_FOLDER, "hospital_integrated.db")
    if not os.path.isfile(database):
        raise SystemExit("Run setup_database.py and load_source_D.py first")
    with open(os.path.join(PROJECT_FOLDER, "sources/source_D/cleaned/source_D.json"), encoding="utf-8") as file:
        source_data = json.load(file)
    connection = sqlite3.connect(database)
    connection.execute("PRAGMA foreign_keys = ON;")
    try:
        passed = validate_source_d(connection, source_data)
    finally:
        connection.close()
    if not passed:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
