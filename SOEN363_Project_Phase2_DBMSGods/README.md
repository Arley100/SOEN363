# Hospital Project Phase 2

## Source A integration

Source A contains TXT records from Dublin Community Hospital in Ireland. This importer reads the accepted records in `sources/source_A/cleaned/source_A.json` and loads the existing relational schema. The export already uses UTC timestamps and Celsius temperatures, so the importer does not apply those conversions a second time.

The Source B and Source C packages are retained as provided. Their importers are not part of this Source A workflow. Source D is not included yet.

## Run the project

Python and pandas are required. The code uses Python 3.7-compatible syntax and pandas operations available in pandas 1.3.5. The tests for this delivery ran on the available Python environment, not on a Windows Python 3.7 installation.

From the Phase 2 folder, run:

```powershell
python setup_database.py
python inspect_source_A.py
python load_source_A.py
python validate_source_A.py
```

`setup_database.py` creates the tables using `schema.sql` and registers the three available sources. It leaves an existing database alone. Do not run `populate.sql` on the integration database: that file contains the earlier sample data.

`inspect_source_A.py` displays the accepted export's entity counts, identifiers, patient fields and admission categories. The raw-data profiling evidence is in `sources/source_A/evidence/`.

`load_source_A.py` reads the JSON once and loads related tables in order. Each named function handles a familiar group: parents, admissions, examinations, diagnoses and discharges, triage and stays, or notes and procedures. All groups share one connection and one transaction. Records are committed only after validation passes.

`validate_source_A.py` compares accepted records with their mappings and stored rows, checks foreign keys and SQLite integrity, and runs the ten queries in `validation.sql`. Results are written to `validation_results/source_A/`. A failed check causes a nonzero exit status. These files describe the latest validation attempt, including an attempt that was rolled back.

## Repeating a run

An existing complete Source A import is validated and left unchanged. It is not appended again. An incomplete import fails validation instead of being silently skipped. This is an initial-load workflow with a no-op rerun, not an update mechanism: changing source values does not update existing database rows. Count checks alone do not establish that every field still matches a changed export.

To rebuild from the source export, first close any database viewer and move `hospital_integrated.db` to a backup folder outside this project. Then run setup and loading again. This rebuild is appropriate for the current Source A-only database. Once other sources are loaded, the full loading sequence for every source must be run to rebuild the integrated database.

The old six `load_source_A_*.py` batch scripts are replaced by `load_source_A.py`. Use the delivered folder as a whole, rather than merging it over a folder that still contains those scripts.

## Mapping decisions

- SQLite assigns integer primary keys, and IdentifierMap records the original ID, source and entity type
- The composite mapping key distinguishes a patient from an admission with the same original ID
- Parent ID mappings replace foreign-key references before inserting dependent records
- No patients are merged based on matching names or demographic similarities; uncertain identities remain separate
- ICD-9 codes remain strings, preserving leading zeros and the original-to-standardized code mapping
- Missing optional information remains NULL, including disease_category when absent from the export
- Death timestamps are reduced to their UTC calendar date for the existing DATE column
- Each source radiology record creates a DiagnosticExamination row and a RadiologyExamination row sharing one ID
- Source A retains the Completed and Active admission statuses

The current loader expects Source A to be loaded first into the shared dictionary. Sharing dictionary entries with later sources must be handled when their importers are implemented.

## Lecture connections

| Implementation | Course material |
| --- | --- |
| DataFrames, selecting fields, head and info | Python Part 1, slides 9–16 |
| Mapping references and converting column types | Python Part 2, slide 21 |
| NULL handling and duplicate detection | Python Part 2, slides 13–18 |
| Tables, composite keys and foreign-key relationships | ER-to-relational tables, slides 5–6 and 11–16 |
| Separate related entities rather than one flattened table | Normalization Parts 1 and 2 |
| INSERT, joins, counts and NOT EXISTS validation | SQL Parts 1 and 2 |
| Primary keys, foreign keys and CHECK constraints | SQL Part 3, slides 13–14 |
| Transactions, rollback and recorded evidence | Data Cleaning, slide 17 |
| Extract, transform and load stages | ETL Part 1, slides 12–16 |

The Python sqlite3 calls, parameter placeholders, lastrowid and exception handling are supporting implementation details. The project handout specifically requires Python imports, parameterized statements, transaction/error handling and consistent identifier conversion. The slides do not provide this complete importer verbatim. Explicit INSERT statements are retained because they make the column mappings and assigned IDs visible.

## Remaining project work

The supplied Source A package contains raw TXT, accepted JSON and cleaning evidence, but no Python script that reproduces raw TXT-to-JSON cleaning. That script is still needed for the handout's reproducible extraction and cleaning requirements. The integration loader does not replace it. Cleaning outcomes are retained as supplied: 8,022 raw records, 7,753 accepted, 65 duplicates removed and 204 quarantined.

Before final submission, complete the other source importers, obtain Source D, document matching decisions across sources, perform the combined integrity checks and analytical queries, rerun the Phase 1 queries, and finish the report. The ten SQL checks are part of validation, not a claim that the whole four-source project is complete.

This folder is a working project package. It includes source data for local development. Prepare the final submission separately according to the handout's exclusions for source files and database files.
