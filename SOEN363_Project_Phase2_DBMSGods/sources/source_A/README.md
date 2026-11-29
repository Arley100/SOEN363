# SOEN 363 Phase 2 — Source A

**European hospital data**

This package contains synthetic hospital records from Ireland. The 12 TXT files preserve the original source data. The cleaned JSON export contains 7,753 records ready for integration, with the original identifiers and a reference to each record's source line.

### Files

| Path | Contents |
| --- | --- |
| `data/raw/source_A_europe/` | One original TXT file per entity type, including patients, admissions and diagnoses. |
| `cleaned/source_A.json` | Source metadata and 12 arrays of accepted records under `entities`. |
| `evidence/field_map.json` | Raw filenames, field names, local keys and the entity each foreign key references. |
| `evidence/counts.csv` | Raw and accepted counts by entity, with separate columns for duplicates and each class of rejection. |
| `evidence/quarantine.csv` | Each quarantined record, its processing stage and the reason for rejection. |
| `evidence/profile.json` | Field types inferred from raw values, missing-value counts and duplicate counts. |
| `evidence/planted_issues.json` | Counts of data-quality problems introduced during generation. |
| `evidence/cleaning_examples.json` | Examples grouped by cleaning rule. Each entry lists the entity, field, original value and cleaned value, in that order. |

### Reading the data

The TXT files use UTF-8 and a pipe (`|`) between fields. Lines beginning with `#` contain metadata. The first nonblank, noncomment line contains the column names. Each subsequent data line counts as one raw record, including malformed lines. Raw timestamps use Dublin local time (`Europe/Dublin`), and raw triage temperatures use degrees Fahrenheit. Ambiguous daylight-saving timestamps include an explicit UTC offset.

The cleaned export stores timestamps in UTC (`YYYY-MM-DD HH:MM:SS`), dates of birth as calendar dates (`YYYY-MM-DD`) and temperatures in degrees Celsius. For example, a raw triage reading of 99.3 °F becomes 37.4 °C. JSON `null` represents a missing value.

### Identifiers and relationships

Read identifiers as strings. The source code `A` applies to every record in the export. The combination of source code, entity type and `source_local_id` identifies the original record. The `raw_ref` field gives its TXT filename and one-based line number.

For example, diagnosis `1` at `diagnoses.txt:5` refers to admission `1000` at `admissions.txt:5`. That admission belongs to patient `1`. Resolve these references within Source A when assigning integrated IDs. If multiple source patient records map to one person, retain a mapping for each original identifier.

The ICD-9 dictionary keeps the original code in `source_local_id` and the standardized code in `icd9_code`. For example, `0389` becomes `038.9`, preserving the leading zero. The 51 accepted dictionary entries use the short and full diagnosis titles from CMS version 32. [CMS ICD-9-CM diagnosis and procedure code titles](https://www.cms.gov/medicare/coding-billing/icd-10-codes/icd-9-cm-diagnosis-procedure-codes-abbreviated-and-full-code-titles)

### Record reconciliation

| Outcome | Records |
| --- | ---: |
| Accepted for integration | 7,753 |
| Exact duplicates removed | 44 |
| Duplicates equivalent after standardization | 21 |
| Quarantined for malformed structure | 7 |
| Quarantined for a conflicting local ID | 3 |
| Quarantined by other validation rules | 194 |
| **Total raw records** | **8,022** |

The 8,022 raw records include seven deliberately malformed clinical notes appended to the initial 8,015 rows. In total, 65 duplicates were removed and 204 records were quarantined. The accepted records include 319 patient records, 611 admissions and 1,484 diagnoses. The patient count is measured before matching identities across records.
