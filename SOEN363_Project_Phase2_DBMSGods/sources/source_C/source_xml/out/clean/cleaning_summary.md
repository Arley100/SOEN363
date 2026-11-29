# Source C (Africa, XML) - Cleaning Summary

Source system `GautengProvincialHIS`, continent Africa. All timestamps are local time SAST (UTC+02:00, no daylight saving); timestamps marked as UTC were converted by adding 2 hours. Output format: `YYYY-MM-DD HH:MM`, birth dates `YYYY-MM-DD`.

**7167 of 8463 raw records (84.7%) are clean and usable.**

## Records per table

`check` must be 0: every raw record is either clean, malformed, rejected or merged.

| table               |   raw |   malformed |   rejected |   merged duplicates |   clean |   check (raw - all others) |
|:--------------------|------:|------------:|-----------:|--------------------:|--------:|---------------------------:|
| staff               |    70 |           0 |          0 |                   0 |      70 |                          0 |
| patients            |   534 |           3 |         21 |                  10 |     500 |                          0 |
| admissions          |   863 |           5 |        117 |                   0 |     741 |                          0 |
| triage              |   679 |           3 |        106 |                   0 |     570 |                          0 |
| unit_stays          |  1751 |          11 |        251 |                   0 |    1489 |                          0 |
| diagnoses           |  1486 |          11 |        215 |                   0 |    1260 |                          0 |
| diagnostic_requests |   537 |           6 |         98 |                   0 |     433 |                          0 |
| imaging             |   495 |           5 |        114 |                   0 |     376 |                          0 |
| procedures          |   291 |           1 |         55 |                   0 |     235 |                          0 |
| discharges          |   830 |           5 |        109 |                   0 |     716 |                          0 |
| clinical_notes      |   927 |           2 |        148 |                   0 |     777 |                          0 |

## Rejected records by rule (see quarantine.csv)

| rule                      | table               |   records |
|:--------------------------|:--------------------|----------:|
| ambiguous_date            | admissions          |         1 |
| ambiguous_date            | clinical_notes      |         3 |
| ambiguous_date            | diagnoses           |         3 |
| ambiguous_date            | diagnostic_requests |         5 |
| ambiguous_date            | imaging             |         2 |
| ambiguous_date            | patients            |         3 |
| ambiguous_date            | triage              |         2 |
| ambiguous_date            | unit_stays          |         1 |
| broken_reference          | clinical_notes      |        19 |
| broken_reference          | diagnoses           |         8 |
| broken_reference          | discharges          |         5 |
| broken_reference          | imaging             |         4 |
| broken_reference          | triage              |         6 |
| broken_reference          | unit_stays          |         5 |
| chronology_error          | diagnoses           |         7 |
| chronology_error          | discharges          |         8 |
| chronology_error          | imaging             |        13 |
| chronology_error          | patients            |         4 |
| chronology_error          | procedures          |        11 |
| chronology_error          | triage              |         6 |
| chronology_error          | unit_stays          |        13 |
| code_not_in_icd9          | diagnoses           |        15 |
| exact_duplicate           | admissions          |         6 |
| exact_duplicate           | clinical_notes      |         5 |
| exact_duplicate           | diagnoses           |        17 |
| exact_duplicate           | diagnostic_requests |         4 |
| exact_duplicate           | discharges          |         6 |
| exact_duplicate           | imaging             |         4 |
| exact_duplicate           | patients            |         4 |
| exact_duplicate           | procedures          |         1 |
| exact_duplicate           | triage              |         5 |
| exact_duplicate           | unit_stays          |        13 |
| inconsistent_reference    | admissions          |        10 |
| invalid_date              | admissions          |         1 |
| invalid_date              | clinical_notes      |         2 |
| invalid_date              | diagnoses           |         1 |
| invalid_date              | imaging             |         2 |
| invalid_date              | procedures          |         1 |
| invalid_date              | unit_stays          |         3 |
| missing_primary_diagnosis | admissions          |        39 |
| missing_required          | admissions          |         8 |
| missing_required          | clinical_notes      |         3 |
| missing_required          | diagnoses           |         9 |
| missing_required          | discharges          |         6 |
| missing_required          | imaging             |         5 |
| missing_required          | patients            |        10 |
| missing_required          | procedures          |         4 |
| missing_required          | triage              |         5 |
| missing_required          | unit_stays          |         8 |
| parent_rejected           | admissions          |        24 |
| parent_rejected           | clinical_notes      |       116 |
| parent_rejected           | diagnoses           |       155 |
| parent_rejected           | diagnostic_requests |        89 |
| parent_rejected           | discharges          |        84 |
| parent_rejected           | imaging             |        84 |
| parent_rejected           | procedures          |        38 |
| parent_rejected           | triage              |        82 |
| parent_rejected           | unit_stays          |       208 |
| status_discharge_mismatch | admissions          |        28 |

## Corrections by rule (see cleaning_log.csv)

Plain dates already in the source format (`YYYY/MM/DD HH:MM`) were converted to ISO without being logged.

| rule                     |   values changed |
|:-------------------------|-----------------:|
| ambiguous_date           |               20 |
| broken_reference         |               28 |
| category_mapping         |             6529 |
| code_not_in_icd9         |               15 |
| date_format_converted    |               10 |
| day_first_date_converted |                5 |
| fahrenheit_to_celsius    |               12 |
| icd9_format              |               26 |
| invalid_date             |               10 |
| invalid_number           |               30 |
| merged_duplicate_patient |               20 |
| name_capitalisation      |               21 |
| placeholder_to_null      |               99 |
| unit_text_removed        |                8 |
| utc_to_sast              |               10 |
| whitespace               |               78 |

## Before and after examples

| rule                     | record            | field       | before                 | after              |
|:-------------------------|:------------------|:------------|:-----------------------|:-------------------|
| ambiguous_date           | patients P0105    | birth_date  | '09/06/2005'           | (null)             |
| ambiguous_date           | patients P0177    | birth_date  | '02/12/1984'           | (null)             |
| broken_reference         | triage T00512     | nurse       | 'S905'                 | (null)             |
| broken_reference         | triage T00377     | nurse       | 'S964'                 | (null)             |
| category_mapping         | patients P0001    | sex         | 'M'                    | 'Male'             |
| category_mapping         | patients P0002    | sex         | 'M'                    | 'Male'             |
| code_not_in_icd9         | diagnoses D00758  | code        | '777.7'                | (null)             |
| code_not_in_icd9         | diagnoses D01014  | code        | '777.7'                | (null)             |
| date_format_converted    | admissions A00273 | admit_dt    | '2022-03-30T10:55'     | '2022-03-30 10:55' |
| date_format_converted    | admissions A00476 | admit_dt    | '13 Mar 2023 13:43'    | '2023-03-13 13:43' |
| day_first_date_converted | triage T00504     | assessed_dt | '14/12/2023 00:16'     | '2023-12-14 00:16' |
| day_first_date_converted | unit_stays W00029 | in_dt       | '29/01/2021 11:06'     | '2021-01-29 11:06' |
| fahrenheit_to_celsius    | triage T00141     | temp_c      | '100.6'                | '38.1'             |
| fahrenheit_to_celsius    | triage T00609     | temp_c      | '103.6'                | '39.8'             |
| icd9_format              | diagnoses D00394  | code        | '84.6'                 | '084.6'            |
| icd9_format              | diagnoses D00433  | code        | '27651'                | '276.51'           |
| invalid_date             | admissions A00515 | admit_dt    | '2023/02/30 09:40'     | (null)             |
| invalid_date             | unit_stays W00343 | in_dt       | '2021/13/25 15:21'     | (null)             |
| invalid_number           | triage T00148     | spo2        | '150'                  | (null)             |
| invalid_number           | triage T00450     | resp_rate   | '0'                    | (null)             |
| merged_duplicate_patient | admissions A00830 | patient_no  | 'P0521'                | 'P0304'            |
| merged_duplicate_patient | admissions A00830 | patient_ref | 'P0521'                | 'P0304'            |
| name_capitalisation      | patients P0060    | surname     | 'SHABALALA'            | 'Shabalala'        |
| name_capitalisation      | patients P0072    | given       | 'pATIENCE'             | 'Patience'         |
| placeholder_to_null      | patients P0033    | kin_cell    | '-'                    | (null)             |
| placeholder_to_null      | patients P0058    | sex         | ''                     | (null)             |
| unit_text_removed        | triage T00200     | temp_c      | '38.5°C'               | '38.5'             |
| unit_text_removed        | triage T00448     | temp_c      | '38.7°C'               | '38.7'             |
| utc_to_sast              | triage T00079     | assessed_dt | '2021/07/08 22:33 UTC' | '2021-07-09 00:33' |
| utc_to_sast              | triage T00265     | assessed_dt | '2022/08/24 19:57Z'    | '2022-08-24 21:57' |
| whitespace               | patients P0041    | sex         | 'F   '                 | 'F'                |
| whitespace               | patients P0055    | given       | '  Tshepo '            | 'Tshepo'           |

## Example rejected records

| rule                      | table      | record_id   | reason                                                               |
|:--------------------------|:-----------|:------------|:---------------------------------------------------------------------|
| exact_duplicate           | patients   | P0025       | identical to an earlier record                                       |
| missing_required          | patients   | P0058       | required field sex unusable (original value '')                      |
| ambiguous_date            | patients   | P0105       | required field birth_date unusable (original value '09/06/2005')     |
| invalid_date              | admissions | A00515      | required field admit_dt unusable (original value '2023/02/30 09:40') |
| broken_reference          | triage     | T00512      | required field nurse unusable (original value 'S905')                |
| code_not_in_icd9          | diagnoses  | D00758      | required field code unusable (original value '777.7')                |
| inconsistent_reference    | admissions | A00524      | nested under patient P0134 but ref says P0343                        |
| parent_rejected           | admissions | A00155      | patients P0058 was rejected                                          |
| chronology_error          | patients   | P0003       | birth date is after an admission                                     |
| status_discharge_mismatch | admissions | A00259      | status is Completed but there is no valid discharge                  |
| missing_primary_diagnosis | admissions | A00546      | completed admission has no valid primary diagnosis                   |

## Patients

- 10 duplicate registrations merged into the existing patient (same name, birth date and sex). See patient_merge_map.csv.

- 12 patients share a name with another patient but have a different birth date. They were NOT merged. See patient_review.csv.
