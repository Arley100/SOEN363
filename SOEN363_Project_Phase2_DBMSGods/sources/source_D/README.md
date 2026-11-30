# Source D — South America, JSON

## Dataset

`continent-d.json` contains 7,271 raw entity records, within the required range of 5,000–10,000. The dataset includes 600 distinct patients and their linked hospital records, all staff and ICD-9 entries, and the original invalid test cases. Retained values and source IDs were preserved during the approved size reduction.

## Cleaning and integration

`clean-d.py` standardizes values, checks required fields and relationships, and exports `cleaned/source_D.json` with the original IDs. Invalid records are saved in `cleaned/quarantine.json` with reasons. Optional missing values remain NULL; invalid optional measurements are set to NULL and logged.

Duplicate IDs are checked within the source. The first accepted occurrence is retained, and additional occurrences are logged. Patients with different IDs are not merged solely because they share a name.

Timestamp offsets are converted to UTC. Timestamps without offsets use Brazil/West, following the source assumption. Birth and death dates remain calendar dates. Order priority Emergency maps to STAT, triage Emergency to Critical, Chest X-ray to X-Ray, and CT Scan to CT. ICD-9 descriptions are standardized using the reference supplied with Source A.

The loader assigns integrated IDs and records their mappings in `IdentifierMap`. General and radiology examinations are combined in the cleaned export and inserted into their two SQL tables.

## Results

| Measure | Records |
| --- | ---: |
| Raw records | 7,271 |
| Duplicate patient excluded | 1 |
| Other records excluded | 5 |
| Accepted records | 7,265 |

The integration export contains 6,665 records because 600 general examination records are represented within the radiology records. Both SQL rows are created during loading. Counts are documented in `cleaned/cleaning_counts.csv`, and validation results are saved in `validation_results/source_D/`.

## Execution

Run from the Phase 2 folder using Python and pandas:

```powershell
python inspection/inspect_source_D.py
python sources/source_D/clean-d.py
python integration/load_source_D.py
python validation/validate_source_D.py
```

The workflow uses JSON output and parameterized SQL inserts. The retained `d_types.py` and `populate_d.sql` files are not used; do not run `populate_d.sql` against the integrated database. See the project README for database setup and rebuilding instructions.
