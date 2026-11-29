# Hospital Project Phase 2

The project currently integrates Source A (TXT, Europe) and Source B (CSV, North America). Source C is retained but not imported yet. Source D has not been supplied.

## Folders

| Folder | Contents |
| --- | --- |
| sources | Teammates' raw files, cleaned exports, cleaners and existing evidence |
| inspection | Profiles of the accepted source exports |
| integration | One self-contained loader for each source |
| validation | Checks for each source and the combined database |
| validation_results | Inspection, integration quarantine, counts and validation evidence by source |

hospital_integrated.db is generated locally in the project root and ignored by Git. No database is included in this working ZIP. Python and pandas are required; the scripts use Python 3.7-compatible syntax and pandas 1.3.5-compatible operations.

## Run from the Phase 2 folder

```powershell
python setup_database.py
python inspection/inspect_source_A.py
python integration/load_source_A.py
python inspection/inspect_source_B.py
python integration/load_source_B.py
python validation/validate_source_A.py
python validation/validate_source_B.py
```

Run the commands separately and stop if one fails. Do not run populate.sql on this database: it contains the earlier Phase 1 sample records.

Each loader uses one transaction for its source. Validation must succeed before committing. Each self-contained loader inserts parent records first and replaces dependent references using IdentifierMap. SourceSystem preserves origin. Matching dictionary entries are reused; conflicting titles stop the import rather than overwrite another source.

## Reruns and rebuilding

Setup leaves an existing database alone. A loader validates an already mapped source and does not append it again. This is not an update mechanism: edited source values are not copied into existing database rows. Counts and clinical checks are not a field-by-field synchronization check.

For a complete rebuild, close the database viewer and move hospital_integrated.db outside the project as a backup. Run the entire sequence above to recreate both sources. Keep the previous project folder outside the Git repository as a backup when replacing the folder with this package. Do not merge directories, because the old root-level scripts would remain.

## Evidence and outstanding work

Source B integration reads Sudhansu's cleaned CSVs without modifying his files. Additional integration exclusions are recorded separately in validation_results/source_B/integration_quarantine.csv. integration_counts.csv reconciles every cleaned input row as accepted or quarantined. Upstream raw-to-clean rejections remain in sources/source_B/out/clean/quarantine.csv and must not be counted twice.

Both importers preserve missing clinical facts as NULL. The decisions below document the transformations required for integration.

The missing Source A TXT-to-JSON cleaning script is still needed for end-to-end reproducibility. Source C and D integration, combined analytics, the Phase 1 queries and the final report remain to be completed. This working ZIP includes source files for development; prepare the submission separately using the handout's submission exclusions.

## Dates, categories and missing values

The supplied cleaner and cleaning_summary.json document fixed Eastern Standard Time (UTC-5), not UTC. Integration adds five hours to each nonempty timestamp and writes seconds in the same format as Source A. This follows a fixed-offset source assumption, not a claim that all North American clocks use EST year-round. The cleaner assumes Z/UTC suffixes in the raw data were erroneous and strips them; this uncertainty is inherited and documented, not resolved by the importer. Birth dates remain calendar dates and temperatures already in Celsius are not converted again.

ER maps to Emergency, Urgent Care to Urgent, Planned to Elective and Day Case to Outpatient. Discharged and Died both describe completed admissions, while Open maps to Active. The original Died label and discharge destination remain recoverable in the source files. Ward maps to General Ward, Emergency Dept to ED, and MICU/SICU to ICU. Triage GREEN/YELLOW/ORANGE/RED maps to Low/Medium/High/Emergency. Principal diagnoses map to Primary.

Source B does not supply date_of_death, current_condition or admitting_professional_id. These remain NULL; the discharging doctor is not substituted for the admitting doctor, and discharge time is not invented as death time.

## Identity and ICD-9

Every imported patient receives an integrated ID independently of Source A. No cross-source person matching is attempted. The upstream cleaner merges records by normalized first name, last name and birth date; it keeps same-name uncertain cases separately. Integration preserves that supplied decision and adds mappings for ten non-surviving original IDs whose survivor was accepted. Thus 679 stored B patients have 689 patient mappings. This matching rule is documented rather than presented as proof that demographic matches always identify one person.

The 19 retained B diagnosis codes are checked against CMS version 32 short and long diagnosis title files already supplied under Source C's reference folder. This requires those reference files but does not import Source C. Eighteen codes are shared with A; 780.60 is added with its CMS titles. Leading zeros remain intact and absent disease categories stay NULL. Dictionary reference rows and alias mappings are counted separately from CSV clinical records.

## Integration quarantine

The additional pass detects unresolved parents, invalid categories or timestamps, incomplete completed admissions and unit stays outside their admission periods. A completed admission lacking an accepted primary diagnosis or discharge is quarantined. Its dependent records are also quarantined with a parent reason. No diagnosis or discharge is invented to retain it. A unit stay that fails chronology is quarantined independently when its admission is otherwise usable.

The cleaned inputs contain 6,567 records. Integration retains 6,217 and quarantines 350. See integration_counts.csv for the entity breakdown and integration_quarantine.csv for the exact row and reason. These are additional exclusions after the teammate's cleaning, not replacements for his original quarantine. The importer does not recover records already excluded by that cleaner or resolve its ambiguous date assumptions.


## Files at the project root

setup_database.py creates the database from schema.sql. populate.sql retains the earlier sample records. README.md contains the run instructions and required integration decisions. The database and Python cache files are ignored by .gitignore.

## Source A decisions

Source A already provides UTC timestamps and Celsius temperatures, so they are not converted again. Date of death is stored as the UTC calendar date to match the existing DATE column. Missing disease categories remain NULL. Patient identities remain separate; no matching based on names is performed. Its 380 radiology records each populate the general examination table and the radiology detail table with the same integrated ID.
