# Hospital Database Integration — Phase 2

## Overview

This project combines hospital data from four sources into one SQLite database, using the schema developed in Phase 1.

The work follows the ETL process:

1. Extract — read the source data
2. Transform — clean the records and match their fields to our common schema
3. Load — insert the accepted records into the database

Each source starts with a different format. Its cleaned output is then used by its integration script.




## Sources and results

| Source | Continent | Original format | Raw records | Accepted records |
| --- | --- | --- | ---: | ---: |
| A | Europe | TXT | 8,022 | 7,753 |
| B | North America | CSV | 7,363 | 6,217 |
| C | Africa | XML | 8,463 | 7,167 |
| D | South America | JSON | 7,271 | 7,265 |
| **Total** | | | **31,119** | **28,402** |

The difference includes invalid records and duplicate occurrences removed or merged during cleaning and integration.

These are source-record counts, not SQL row counts. Some examinations populate two related tables, and shared ICD-9 dictionary entries are stored only once.

The integrated database contains **2,098 patients and 2,803 admissions**.


## Cleaning and standardization

Pandas DataFrames let us work with each group of records as a table in Python. We use them to inspect columns, count missing values and duplicates, select or rename fields, convert dates, and map original IDs to integrated IDs.

The integration scripts match each source’s structure to the common database schema. Different labels are also standardized so they can be queried together. For example, an admission labelled `ER` is represented as `Emergency` afterwards.

Dates and times when something happens at the hospital are stored in UTC:

| Source | Time conversion |
| --- | --- |
| A | Its cleaner converts Dublin local time to UTC |
| B | Integration converts the cleaner’s fixed UTC−5 times to UTC |
| C | Integration converts SAST, UTC+2, to UTC |
| D | The cleaner uses each timestamp’s offset; missing offsets use Brazil/West |

Optional missing information remains `NULL`. Records with unresolved required values, references or chronological problems are excluded and recorded with a reason.

Previously, Source B excluded 796 records during cleaning and another 350 during integration. The cleaner was missing a final check for completed admissions without an accepted primary diagnosis or discharge. We added this check using its existing quarantine log and counters. It excludes the 82 incomplete admissions and their 268 related records before exporting the cleaned CSVs. Source B now excludes all 1,146 records during one cleaning run and keeps the same 6,217 accepted records. For the supplied datasets, no further exclusions are needed during integration. The loaders still check the data before inserting it into the database.


## Handling IDs from different sources

Different hospitals can use the same ID for different people. For example, patient `1` in Source A is not automatically the same person as patient `1` in Source B.

We added two tables to keep these records separate and traceable.

### SourceSystem

This table identifies each source by its code, continent and original format.

For example, source system `2` represents Source B, from North America, using CSV files.

### IdentifierMap

This table records the connection between:

- The source system
- The entity type, such as Patient or Admission
- The original ID in that source
- The ID used in the integrated database

When inserting a patient, we leave out `patient_id`. Since it is an `INTEGER PRIMARY KEY`, SQLite assigns a new ID. Python reads that ID immediately afterward using `cursor.lastrowid`.

For example:

| Source | Entity | Original ID | Integrated ID |
| --- | --- | ---: | ---: |
| B | Patient | 1 | 320 |

This means Source B’s patient `1` is stored as patient `320` in our database.

When loading an admission belonging to that patient, we look up the mapping and use `320` as its patient reference. The admission receives its own new ID, which is then used by its diagnoses, notes and other related records.

This is why we load parent records before their dependent records.

No patients are merged across sources. When the B and C cleaners merge duplicate patient registrations, their additional original IDs are retained as alias mappings to the surviving patient.


## Loading and validation

The integration scripts use SQL `INSERT` statements with parameters to pass record values to SQLite.

Each source is loaded within one transaction:

1. Begin the transaction
2. Insert records and their ID mappings
3. Run validation
4. Commit if the checks pass, or roll back if an error occurs

Foreign keys connect the related tables. Validation also checks record counts, ID mappings, database integrity and clinical rules, including:

- Discharge occurs after admission
- Unit exit occurs after unit entry
- Examinations and procedures occur within the admission period
- Completed admissions have a primary diagnosis and discharge record
- Admission status agrees with discharge information

All four sources pass the implemented checks. Results are saved in `validation_results/`.


## Project organization

| Location | Contents |
| --- | --- |
| `schema.sql` | Database tables and constraints |
| `setup_database.py` | Database creation |
| `populate.sql` | Phase 1 sample data |
| `sources/` | Raw data, cleaners and cleaned outputs |
| `inspection/` | Source inspection scripts |
| `integration/` | Source loading scripts |
| `validation/` | Validation scripts and SQL checks |
| `validation_results/` | Saved counts and validation results |
| `queries/` | Demonstration queries |


## Running the project

Python and pandas are required then open a terminal in the Phase 2 folder.

The project includes cleaned outputs for all four sources. 

To create and populate the database, run:

```powershell
python setup_database.py
python integration/load_source_A.py
python integration/load_source_B.py
python integration/load_source_C.py
python integration/load_source_D.py
```

Then validate the integrated database:

```powershell
python validation/validate_source_A.py
python validation/validate_source_B.py
python validation/validate_source_C.py
python validation/validate_source_D.py
```

Run each command separately and stop if one fails. Do not run `populate.sql` on the integrated database.

Cleaning instructions are kept with each source. Cleaners only need to be rerun when reproducing the cleaning stage or changing its input or rules.

Repeating a loader checks the existing import without adding it again. It does not update previously loaded values. To rebuild after changing the data, close the database viewer, move `hospital_integrated.db` outside the repository as a backup, and repeat the creation and loading commands.


## Assumptions and limitations

- **Timezones:** When a date and time had no timezone, we used the source’s documented assumption. Source B uses EST (UTC−5), and Source D uses Brazil/West. Some dates and times in Source B were labelled UTC, but its cleaner assumes those labels were added by mistake and treats the times as EST instead

- **Ambiguous dates:** In Source B, when both the first and second numbers are 12 or less, the cleaner assumes day/month/year. For example, 03/04/2007 becomes April 3, 2007. When one number is greater than 12, it must be the day, so the order is clear: 25/04/2007 is day/month/year, while 04/25/2007 is month/day/year. Both become April 25, 2007

- **Missing information:** The sources contain different levels of detail, reflecting how hospitals may record and export information differently in a realistic simulation. Not every source provides every field in the shared schema, so missing optional information remains NULL rather than being invented

- **Patient matching:** Patients from different hospitals remain separate unless there is enough evidence to identify them as the same person. We did not merge patients across sources just because they shared a name


## Demonstration queries

The six Task 6 queries are in `queries/demonstration.sql`. Their results are in `validation_results/demonstration/`.

### Phase 1 queries

The 20 Phase 1 queries and their results on the integrated database are documented in Section 9 and Appendix A of our Phase 2 report.


## Submission

The final report describes the method, results, schema changes, assumptions, team contributions and AI use.
We keep the source datasets and database for the demonstration. Exclude them from the submitted files.