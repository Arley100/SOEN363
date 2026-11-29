# Source C (Africa, XML) - Initial Profile

## Record counts

| table               |   loaded |   malformed |   total |
|:--------------------|---------:|------------:|--------:|
| staff               |       70 |           0 |      70 |
| patients            |      531 |           3 |     534 |
| admissions          |      858 |           5 |     863 |
| triage              |      676 |           3 |     679 |
| unit_stays          |     1740 |          11 |    1751 |
| diagnoses           |     1475 |          11 |    1486 |
| diagnostic_requests |      531 |           6 |     537 |
| imaging             |      490 |           5 |     495 |
| procedures          |      290 |           1 |     291 |
| discharges          |      825 |           5 |     830 |
| clinical_notes      |      925 |           2 |     927 |

Malformed records (missing or bad ID) are listed in malformed_records.csv.

## Fields

Type shows how many non-missing values match it. Missing = absent or one of ['', 'n/a', '-', 'unknown'].

### staff

| field      | type   |   missing |
|:-----------|:-------|----------:|
| staff_no   | text   |         0 |
| given      | text   |         0 |
| surname    | text   |         0 |
| role       | text   |         0 |
| department | text   |         0 |

### patients

| field        | type           |   missing |
|:-------------|:---------------|----------:|
| patient_no   | text           |         0 |
| given        | text           |         0 |
| surname      | text           |         3 |
| birth_date   | date (524/527) |         4 |
| sex          | text           |         3 |
| address      | text           |        32 |
| cell         | text           |        47 |
| kin_name     | text           |        78 |
| kin_cell     | text           |        82 |
| vital_status | text           |         0 |

### admissions

| field        | type               |   missing |
|:-------------|:-------------------|----------:|
| admission_no | text               |         0 |
| patient_ref  | text               |         0 |
| admit_dt     | datetime (851/854) |         4 |
| category     | text               |         4 |
| arrived_via  | text               |         0 |
| complaint    | text               |         4 |
| medical_aid  | text               |         6 |
| status       | text               |         0 |
| patient_no   | text               |         0 |

### triage

| field        | type               |   missing |
|:-------------|:-------------------|----------:|
| triage_no    | text               |         0 |
| nurse        | text               |         0 |
| assessed_dt  | datetime (669/676) |         0 |
| bp           | text               |         0 |
| pulse        | integer (673/673)  |         3 |
| resp_rate    | integer (676/676)  |         0 |
| temp_c       | decimal (665/676)  |         0 |
| spo2         | integer (676/676)  |         0 |
| pain         | integer (675/676)  |         0 |
| symptoms     | text               |         0 |
| allergies    | text               |         5 |
| current_meds | text               |         4 |
| sats         | text               |         5 |
| admission_no | text               |         0 |

### unit_stays

| field           | type                 |   missing |
|:----------------|:---------------------|----------:|
| stay_no         | text                 |         0 |
| doctor          | text                 |         0 |
| unit            | text                 |         4 |
| ward            | text                 |         4 |
| room            | text                 |         0 |
| bed             | text                 |         4 |
| in_dt           | datetime (1732/1736) |         4 |
| out_dt          | datetime (1712/1712) |        28 |
| transfer_reason | text                 |       815 |
| admission_no    | text                 |         0 |

### diagnoses

| field        | type                 |   missing |
|:-------------|:---------------------|----------:|
| dx_no        | text                 |         0 |
| doctor       | text                 |         0 |
| kind         | text                 |         3 |
| code         | text                 |         6 |
| dx_dt        | datetime (1469/1475) |         0 |
| admission_no | text                 |         0 |

### diagnostic_requests

| field        | type               |   missing |
|:-------------|:-------------------|----------:|
| request_no   | text               |         0 |
| doctor       | text               |         0 |
| priority     | text               |         0 |
| requested_dt | datetime (523/531) |         0 |
| reason       | text               |         3 |
| status       | text               |         0 |
| admission_no | text               |         0 |

### imaging

| field        | type               |   missing |
|:-------------|:-------------------|----------:|
| imaging_no   | text               |         0 |
| radiographer | text               |         0 |
| modality     | text               |         2 |
| body_part    | text               |         0 |
| performed_dt | datetime (480/487) |         3 |
| status       | text               |         0 |
| image_ref    | text               |         0 |
| report       | text               |         4 |
| admission_no | text               |         0 |
| request_no   | text               |         0 |

### procedures

| field        | type               |   missing |
|:-------------|:-------------------|----------:|
| proc_no      | text               |         0 |
| surgeon      | text               |         0 |
| proc_code    | decimal (290/290)  |         0 |
| proc_name    | text               |         2 |
| proc_dt      | datetime (285/288) |         2 |
| admission_no | text               |         0 |

### discharges

| field        | type               |   missing |
|:-------------|:-------------------|----------:|
| discharge_no | text               |         0 |
| doctor       | text               |         0 |
| discharge_dt | datetime (822/822) |         3 |
| destination  | text               |         3 |
| condition    | text               |         0 |
| medication   | text               |        15 |
| follow_up    | text               |        19 |
| appointments | text               |       263 |
| admission_no | text               |         0 |

### clinical_notes

| field                  | type               |   missing |
|:-----------------------|:-------------------|----------:|
| note_no                | text               |         0 |
| admission_no           | text               |         0 |
| author                 | text               |         0 |
| note_type              | text               |         3 |
| written_dt             | datetime (921/925) |         0 |
| text                   | text               |         3 |
| planned_investigations | text               |       728 |

## Duplicates

| table               |   exact duplicates |   repeated IDs |
|:--------------------|-------------------:|---------------:|
| staff               |                  0 |              0 |
| patients            |                  4 |              4 |
| admissions          |                  6 |              6 |
| triage              |                  5 |              5 |
| unit_stays          |                 13 |             13 |
| diagnoses           |                 17 |             17 |
| diagnostic_requests |                  4 |              4 |
| imaging             |                  4 |              4 |
| procedures          |                  1 |              1 |
| discharges          |                  6 |              6 |
| clinical_notes      |                  5 |              5 |

## Formatting differences and invalid values

### Category labels

- admissions.category: 'Casualty' x522, 'Urgent' x108, 'Booked' x72, 'Emergency' x65, 'Day Clinic' x40, 'Neonatal' x12, 'Elective' x10, 'casualty' x4, '  Casualty ' x3, 'DAY CLINIC' x2, 'cASUALTY' x2, ' Casualty' x2, ' Booked' x2, 'neonatal' x1, ' Neonatal' x1, 'CASUALTY' x1, 'dAY CLINIC' x1, '-' x1, 'Booked   ' x1, 'EMERGENCY' x1, 'uRGENT' x1, 'N/A' x1, '  Urgent ' x1, 'Casualty   ' x1, 'ELECTIVE' x1, None x1, '' x1
- admissions.status: 'Discharged' x800, 'Admitted' x18, 'Deceased' x15, 'In Ward' x15, 'dISCHARGED' x4, '  Discharged ' x2, 'DISCHARGED' x2, ' Discharged' x1, 'discharged' x1
- unit_stays.unit: 'Casualty' x641, 'Medical Ward' x531, 'Surgical Ward' x232, 'ICU' x174, 'Cardiac ICU' x50, 'Trauma Unit' x45, 'CCU' x24, 'Neonatal Ward' x14, 'cASUALTY' x3, 'ICU   ' x3, 'Medical  Ward' x3, 'CASUALTY' x2, 'Casualty   ' x2, 'Unknown' x2, 'Medical Ward   ' x2, '  Casualty ' x2, 'icu' x2, 'N/A' x1, 'sURGICAL WARD' x1, 'CARDIAC ICU' x1, 'ccu' x1, 'trauma unit' x1, '' x1, 'mEDICAL WARD' x1, 'casualty' x1
- triage.sats: 'Orange' x258, 'Yellow' x165, 'Red' x158, 'Green' x70, ' Orange' x4, 'Orange   ' x2, '-' x2, 'oRANGE' x2, 'Yellow   ' x2, ' Red' x2, None x1, 'gREEN' x1, 'ORANGE' x1, 'orange' x1, 'N/A' x1, 'RED' x1, '  Yellow ' x1, '' x1, 'red' x1, 'YELLOW' x1, 'yellow' x1
- diagnoses.kind: 'Principal' x704, 'Additional' x504, 'Primary' x133, 'Secondary' x121, 'pRINCIPAL' x3, ' Principal' x2, 'Unknown' x2, 'Principal   ' x2, '  Additional ' x1, 'Secondary   ' x1, 'ADDITIONAL' x1, 'N/A' x1
- discharges.destination: 'Home' x692, 'Rehab Facility' x57, 'Transfer Out' x46, 'Deceased' x11, 'RIP' x4, 'hOME' x3, '  Home ' x3, 'Rehab  Facility' x2, 'Unknown' x2, 'HOME' x1, ' Home' x1, 'Home   ' x1, 'home' x1, '-' x1
- patients.sex: 'M' x233, 'F' x221, 'Male' x32, 'Female' x32, 'f' x3, '' x2, '  F ' x2, ' F' x2, 'F   ' x1, '-' x1, 'FEMALE' x1, 'M   ' x1

### Dates not in YYYY/MM/DD HH:MM

- patients.birth_date: 3 bad, e.g. ['09/06/2005', '02/12/1984', '01/04/1970']
- admissions.admit_dt: 4 bad, e.g. ['2022-03-30T10:55', '2023/02/30 09:40', '10/05/2022 09:41']
- triage.assessed_dt: 7 bad, e.g. ['14/12/2023 00:16', '2021/07/08 22:33 UTC', '2022/08/24 19:57Z']
- unit_stays.in_dt: 7 bad, e.g. ['12/08/2023 20:07', '2025-01-23T11:27', '29/01/2021 11:06']
- diagnoses.dx_dt: 7 bad, e.g. ['2023-05-27T15:42', '01/05/2021 23:27', '01/09/2023 10:13']
- imaging.performed_dt: 9 bad, e.g. ['2022/03/19 22:25 +00:00', '03/01/2025 22:24', '2022/03/24 25:48']
- procedures.proc_dt: 4 bad, e.g. ['2022/13/09 03:36', '2021-09-15T13:33', '16/11/2021 08:18']
- clinical_notes.written_dt: 6 bad, e.g. ['02/09/2021 21:21', '2021/11/10 22:51 UTC', '2023/13/03 06:22']

### Triage values that are not numbers or out of range

- pulse (20-250): 5 bad, e.g. ['0', '999', '1200', '1200']
- resp_rate (4-60): 9 bad, e.g. ['0', '300', '300', '300']
- spo2 (50-100): 4 bad, e.g. ['150', '-5', '150', '-5']
- pain (0-10): 2 bad, e.g. ['ten', '-1']
- temp_c (30-45): 28 bad, e.g. ['100.6', '38.5°C', '38.7°C', '3.7']

### ICD-9 codes not in the 000.00 / V00.00 / E000.0 format

- 26 of 1469, e.g. ['84.6', '27651', 'ICD9:366.9', '5409', '01190', 'ICD9:401.9']
