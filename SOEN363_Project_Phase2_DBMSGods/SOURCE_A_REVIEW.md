# Source A implementation review

## Changes

The six loading scripts are combined into load_source_A.py. The SQL INSERT statements, selected columns and order of entity loading are preserved. Two small functions replace repeated code: read_ids retrieves parent mappings and save_mapping inserts a source-to-integrated mapping.

One transaction now covers the entire source. Previously each script committed its own batch, so a later failure could leave earlier batches loaded. Validation now runs before the complete import is committed. An existing partial import is reported rather than treated as completed.

The validator can be called from the importer or run directly. Source identifiers are checked for missing, blank and duplicate values. The original seven SQL checks remain, with three checks added for admission status consistency, empty dictionary keys and missing radiology detail rows. The command exits unsuccessfully when validation fails.

Setup, inspection, loading and validation resolve files relative to the script folder. Setup uses a transaction for the schema and source registrations and removes a newly created incomplete database after a SQL setup failure. Setup never overwrites an existing database.

The schema, sample population data and all source packages remain unchanged. No patient data was merged, regenerated or rewritten. The earlier batch script filenames are retired. Comments retain the direct explanatory style without terminal periods.

## Verification

- Rebuilt Source A from the supplied accepted JSON in an empty database
- Compared every row in all 15 tables with the uploaded database, including all 7,753 IdentifierMap rows: identical
- All 12 entity count comparisons pass with no missing or unexpected source identifiers
- Foreign-key violations: 0
- SQLite integrity: ok
- All 10 SQL validation queries return 0 problem rows
- Reran the loader and confirmed no rows changed or duplicated
- Injected a missing admission reference in a late procedure record in an isolated test copy and confirmed all inserts rolled back
- Injected a procedure timestamp before admission in an isolated test copy and confirmed validation caused all inserts to roll back
- Removed one mapping in an isolated test copy and confirmed the partial import was reported without further changes
- Checked Python files for Python 3.7 syntax compatibility

Failure tests ran only on temporary copies. None of those artificial errors is included in the source files or validation results in this package.

## Scope

This delivery refines the cleaned-export-to-SQL integration. It does not claim to supply the missing upstream TXT cleaner or complete Sources B, C and D. See README.md for run instructions, lecture connections and remaining requirements.
