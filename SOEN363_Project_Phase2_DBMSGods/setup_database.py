from pathlib import Path
PROJECT_FOLDER = Path(__file__).resolve().parent
import sqlite3
import os

# 1. Check that we are creating a new database
os.chdir(PROJECT_FOLDER)
database_name = "hospital_integrated.db"

if os.path.exists(database_name):
    print("The database already exists. No changes were made.")

else:
    # 2. Connect to SQLite and create the database file
    connection = sqlite3.connect(database_name)

    try:
        connection.execute("PRAGMA foreign_keys = ON;")

        # 3. Run our existing schema.sql to create the tables
        with open("schema.sql", "r", encoding="utf-8") as file:
            schema = file.read()

        connection.executescript("BEGIN;\n" + schema)

        # 4. Insert the four available sources
        sources = [
            (1, "A", "Europe", "TXT"),
            (2, "B", "North America", "CSV"),
            (3, "C", "Africa", "XML"),
            (4, "D", "South America", "JSON")
        ]

        connection.executemany("""
            INSERT INTO SourceSystem (
                source_system_id,
                source_code,
                continent,
                file_format
            )
            VALUES (?, ?, ?, ?);
        """, sources)

        connection.commit()

        # 5. Display the inserted rows
        cursor = connection.execute("""
            SELECT *
            FROM SourceSystem
            ORDER BY source_system_id;
        """)

        for row in cursor:
            print(row)

        print("Database setup complete.")

    except sqlite3.Error as error:
        connection.rollback()
        print("Database setup failed:", error)
        connection.close()
        os.remove(database_name)
        raise

    finally:
        connection.close()
