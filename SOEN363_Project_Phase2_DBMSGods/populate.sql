-- ============================================================
-- populate.sql
-- Synthetic Fictional Dataset — SOEN 363 Project Phase 1
-- Concordia University | Hospital Management System
--
-- LEGAL NOTICE: All records are ENTIRELY FICTITIOUS and
-- SYNTHETIC. No real patient names, phone numbers, or
-- personally identifiable information (PII) are used.
--
-- Designed to satisfy positive test cases for Q1–Q20.
-- Compatible with SQLite (PRAGMA foreign_keys = ON) and
-- PostgreSQL (remove PRAGMA line).
-- ============================================================

PRAGMA foreign_keys = ON;

-- ============================================================
-- 1. ICD9_Dictionary  (15 codes)
-- ============================================================
INSERT INTO ICD9_Dictionary (icd9_code, short_description, long_description, disease_category) VALUES
('410.90', 'Acute Myocardial Infarction',   'Acute myocardial infarction of unspecified site, episode of care unspecified',         'Cardiovascular'),
('428.0',  'Congestive Heart Failure',       'Congestive heart failure, unspecified',                                                 'Cardiovascular'),
('486',    'Pneumonia, Unspecified',         'Pneumonia, organism unspecified',                                                       'Respiratory'),
('250.00', 'Diabetes Mellitus Type 2',       'Diabetes mellitus without mention of complication, type II or unspecified type',        'Endocrine'),
('414.01', 'Coronary Artery Disease',        'Coronary atherosclerosis of native coronary artery',                                    'Cardiovascular'),
('491.21', 'COPD with Acute Exacerbation',   'Obstructive chronic bronchitis with (acute) exacerbation',                             'Respiratory'),
('038.9',  'Septicemia, Unspecified',        'Unspecified septicemia',                                                                'Infectious'),
('820.8',  'Femoral Neck Fracture',          'Fracture of neck of femur, unspecified',                                               'Musculoskeletal'),
('518.81', 'Acute Respiratory Failure',      'Acute respiratory failure',                                                            'Respiratory'),
('427.31', 'Atrial Fibrillation',            'Atrial fibrillation',                                                                  'Cardiovascular'),
('585.9',  'Chronic Kidney Disease',         'Chronic kidney disease, unspecified',                                                  'Renal'),
('599.0',  'Urinary Tract Infection',        'Urinary tract infection, site not specified',                                          'Genitourinary'),
('276.51', 'Dehydration',                    'Dehydration',                                                                          'Metabolic'),
('715.96', 'Osteoarthritis, Knee',           'Osteoarthrosis, unspecified whether generalized or localized, lower leg',              'Musculoskeletal'),
('401.9',  'Essential Hypertension',         'Essential hypertension, unspecified',                                                  'Cardiovascular');

-- ============================================================
-- 2. Staff  (10 healthcare professionals)
--    Roles implied by context: 1-2,7-8 = Physicians/Cardiologists
--    3,9 = Surgeons | 4,5,10 = Nurses | 6 = Radiology Technician
-- ============================================================
INSERT INTO Staff (staff_id, first_name, last_name) VALUES
(1,  'Marcus',   'Reid'),
(2,  'Lisa',     'Chen'),
(3,  'Samuel',   'Park'),
(4,  'Amy',      'Walsh'),
(5,  'Brian',    'Torres'),
(6,  'Rachel',   'Kim'),
(7,  'Olivia',   'Stone'),
(8,  'Nathan',   'Wells'),
(9,  'Patricia', 'Lee'),
(10, 'David',    'Fox');

-- ============================================================
-- 3. Patients  (20 patients; P6 and P20 have 0 admissions — Q2/Q6)
--    All names, phones, and addresses are entirely fictional.
-- ============================================================
INSERT INTO Patients (patient_id, first_name, last_name, date_of_birth, gender, address, phone_number, emergency_contact_name, emergency_contact_phone, life_status, date_of_death) VALUES
(1,  'Harold',   'Vance',     '1958-03-15', 'Male',   '14 Birchwood Ave, Springfield',      '(555) 000-1101', 'Margaret Vance',    '(555) 000-1102', 'Alive', NULL),
(2,  'Celeste',  'Moreau',    '1970-07-22', 'Female', '82 Elmhurst Rd, Lakewood',            '(555) 000-1201', 'Frank Moreau',      '(555) 000-1202', 'Alive', NULL),
(3,  'Rupert',   'Ashby',     '1945-11-30', 'Male',   '5 Crescent Lane, Millford',           '(555) 000-1301', 'Dorothy Ashby',     '(555) 000-1302', 'Alive', NULL),
(4,  'Vivienne', 'Holloway',  '1952-08-10', 'Female', '310 Maple Blvd, Cedartown',           '(555) 000-1401', 'Gerald Holloway',   '(555) 000-1402', 'Alive', NULL),
(5,  'Theodore', 'Bastian',   '1968-05-20', 'Male',   '7 Oakdale Crt, Newbury',              '(555) 000-1501', 'Sandra Bastian',    '(555) 000-1502', 'Alive', NULL),
(6,  'Ingrid',   'Sorensen',  '1975-12-01', 'Female', '29 Willow Way, Ferndale',             '(555) 000-1601', 'Axel Sorensen',     '(555) 000-1602', 'Alive', NULL),
(7,  'Clement',  'Dupont',    '1963-09-14', 'Male',   '100 Riverstone Dr, Ashbrook',         '(555) 000-1701', 'Elise Dupont',      '(555) 000-1702', 'Alive', NULL),
(8,  'Portia',   'Nkemdirim', '1982-02-28', 'Female', '55 Sycamore St, Westgate',            '(555) 000-1801', 'Felix Nkemdirim',   '(555) 000-1802', 'Alive', NULL),
(9,  'Alistair', 'Drummond',  '1955-04-18', 'Male',   '203 Highland Terr, Bridgeport',       '(555) 000-1901', 'Fiona Drummond',    '(555) 000-1902', 'Alive', NULL),
(10, 'Nadia',    'Petrov',    '1978-11-03', 'Female', '8 Larchwood Pl, Stonehaven',          '(555) 000-2001', 'Ivan Petrov',       '(555) 000-2002', 'Alive', NULL),
(11, 'Reginald', 'Stafford',  '1960-06-25', 'Male',   '47 Sable Crescent, Northgate',        '(555) 000-2101', 'Eleanor Stafford',  '(555) 000-2102', 'Alive', NULL),
(12, 'Amara',    'Osei',      '1990-03-15', 'Female', '16 Cobalt Ave, Eastfield',            '(555) 000-2201', 'Kwame Osei',        '(555) 000-2202', 'Alive', NULL),
(13, 'Lionel',   'Graves',    '1940-09-08', 'Male',   '72 Briar Hill Rd, Westwood',          '(555) 000-2301', 'Irene Graves',      '(555) 000-2302', 'Deceased', '2022-12-12'),
(14, 'Miriam',   'Fontaine',  '1948-07-31', 'Female', '33 Juniper Ct, Pineview',             '(555) 000-2401', 'Claude Fontaine',   '(555) 000-2402', 'Alive', NULL),
(15, 'Desmond',  'Calloway',  '1985-01-15', 'Male',   '9 Foxglove Lane, Clearwater',         '(555) 000-2501', 'Patricia Calloway', '(555) 000-2502', 'Alive', NULL),
(16, 'Sylvia',   'Harrington','1972-04-22', 'Female', '60 Copper Ridge Dr, Maplewood',       '(555) 000-2601', 'Robert Harrington', '(555) 000-2602', 'Alive', NULL),
(17, 'Winston',  'Fairclough','1967-11-30', 'Male',   '124 Chestnut Ave, Hillcrest',         '(555) 000-2701', 'Evelyn Fairclough', '(555) 000-2702', 'Alive', NULL),
(18, 'Bernadette','Marchetti', '1958-08-14', 'Female', '77 Tulip Walk, Rosewood',            '(555) 000-2801', 'Lorenzo Marchetti', '(555) 000-2802', 'Alive', NULL),
(19, 'Cornelius','Thibault',  '1944-02-28', 'Male',   '38 Amber Crescent, Glenfield',        '(555) 000-2901', 'Helena Thibault',   '(555) 000-2902', 'Deceased', '2022-05-15'),
(20, 'Josephine','Kavanagh',  '1980-06-10', 'Female', '501 Magnolia Blvd, Riverside',        '(555) 000-3001', 'Patrick Kavanagh',  '(555) 000-3002', 'Alive', NULL);

-- ============================================================
-- 4. Admission  (23 admissions)
--    P6 (patient_id=6) and P20 (patient_id=20) have NO admissions
--    → satisfies Q2 (patient with 0 admissions) and Q6.
--    P1 (patient_id=1) has 4 admissions → satisfies Q2 (>3 admissions).
--    Adm 15 is 'Active' (ongoing) → no DischargeRecord → satisfies Q4 integrity.
-- ============================================================
-- Admitting professionals are assigned from the existing physicians.
-- Current condition is the latest recorded condition for each admission.
INSERT INTO Admission (admission_id, patient_id, admission_datetime, admission_type, admission_source, reason_for_visit, insurance_info, admission_status, admitting_professional_id, current_condition) VALUES
-- Patient 1: 4 admissions (Q2/Q6 — more than 3)
(1,  1,  '2020-01-10 09:00:00', 'Emergency', 'Emergency Department', 'Chest pain and shortness of breath',             'HealthFirst Plan A',  'Completed', 1, 'Stable, resolved pneumonia'),
(2,  1,  '2021-03-20 14:00:00', 'Emergency', 'Emergency Department', 'Acute chest pain, diaphoresis',                  'HealthFirst Plan A',  'Completed', 2, 'Stable post-AMI, good recovery'),
(3,  1,  '2022-06-01 07:00:00', 'Emergency', 'Emergency Department', 'Severe dyspnea, bilateral leg oedema',           'HealthFirst Plan A',  'Completed', 1, 'Stable, euvolaemic at discharge'),
(4,  1,  '2023-09-05 11:00:00', 'Emergency', 'Emergency Department', 'COPD exacerbation, productive cough',            'HealthFirst Plan A',  'Completed', 7, 'Improved, stable COPD'),
-- Patient 2: 2 admissions; Adm 5 has both radiology and surgery (Q4)
(5,  2,  '2021-05-10 13:00:00', 'Emergency', 'Emergency Department', 'Left hip fracture following fall',               'BlueCross Shield B',  'Completed', 3, 'Stable post-ORIF, mobilising with aid'),
(6,  2,  '2022-11-01 10:00:00', 'Elective',  'Physician Referral',   'Diabetes management and optimization',           'BlueCross Shield B',  'Completed', 7, 'Stable, diabetes better controlled'),
-- Patient 3: 1 admission; ICU stay >7 days (Q5)
(7,  3,  '2023-01-05 06:00:00', 'Emergency', 'Emergency Department', 'Sepsis, hypotension, altered mental status',     'MediCare Plus C',     'Completed', 2, 'Recovered from sepsis, fully alert'),
-- Patient 4: 1 admission; ED→ICU transfer (Q7); surgery before ICU (Q10)
(8,  4,  '2023-04-01 08:00:00', 'Emergency', 'Emergency Department', 'Acute respiratory failure, hypoxia',             'Unified Health D',    'Completed', 2, 'Stable, home O2 arranged'),
-- Patient 5: 1 admission; discharged WITHOUT surgery (Q3)
(9,  5,  '2022-08-15 10:00:00', 'Emergency', 'Emergency Department', 'Severe dehydration, electrolyte imbalance',      'WellCare Plan E',     'Completed', 7, 'Rehydrated, electrolytes normalised'),
-- Patient 7: 2 admissions; multiple radiology exams (Q11)
(10, 7,  '2021-07-08 09:00:00', 'Emergency', 'Emergency Department', 'Palpitations, irregular heart rate',             'Harmony Health F',    'Completed', 8, 'Stable, AF rate-controlled'),
(11, 7,  '2022-04-20 11:00:00', 'Urgent',    'Physician Referral',   'CKD monitoring, worsening creatinine',           'Harmony Health F',    'Completed', 1, 'Stable CKD stage 3b, optimised'),
-- Patient 8: 1 admission; NO radiology exams (Q11)
(12, 8,  '2023-02-10 14:00:00', 'Elective',  'Physician Referral',   'Elective knee evaluation for osteoarthritis',    'Premier Care G',      'Completed', 7, 'Stable, conservative knee management'),
-- Patient 9: 1 admission; CCU stay >7 days; AMI primary diagnosis (Q5, Q8)
(13, 9,  '2023-03-10 07:00:00', 'Emergency', 'Emergency Department', 'Acute chest pain, ST elevation on ECG',          'Horizon Benefit H',   'Completed', 8, 'Stable post-STEMI, EF 44%'),
-- Patient 10: 1 admission; Discharge Summary contains "SEPSIS" (Q12)
(14, 10, '2023-05-01 09:00:00', 'Emergency', 'Emergency Department', 'High fever, rigors, hypotension — sepsis workup','AllState Medical I',  'Completed', 2, 'Resolved septic shock, alert and stable'),
-- Patient 11: ONGOING admission — no DischargeRecord (integrity check)
(15, 11, '2024-01-15 08:00:00', 'Emergency', 'Emergency Department', 'Blunt trauma, motor vehicle accident',           'HealthFirst Plan J',  'Active', 3, 'Trauma evaluation in progress'),
-- Patient 12: 1 admission; Emergency triage priority (Q1)
(16, 12, '2023-06-20 02:00:00', 'Emergency', 'Emergency Department', 'Cardiac arrest, resuscitated in field',          'BlueCross Shield K',  'Completed', 8, 'Neurologically intact post-arrest'),
-- Patient 13: 1 admission; ICU + AMI primary (Q8); patient is Deceased
(17, 13, '2022-12-01 06:00:00', 'Emergency', 'Emergency Department', 'Acute myocardial infarction, cardiogenic shock', 'MediCare Plus L',     'Completed', 8, 'Deceased — cardiogenic shock'),
-- Patient 14: 1 admission; ICU + AMI primary (Q8)
(18, 14, '2023-07-10 10:00:00', 'Emergency', 'Emergency Department', 'Acute chest pain, troponin elevation',           'Unified Health M',    'Completed', 8, 'Stable post-PCI, EF 52%'),
-- Patient 15: 1 admission
(19, 15, '2023-08-05 08:00:00', 'Urgent',    'Physician Referral',   'Community-acquired pneumonia, fever 39.4C',      'WellCare Plan N',     'Completed', 7, 'Resolved pneumonia, afebrile'),
-- Patient 16: 1 admission; High triage (Q1)
(20, 16, '2023-09-15 15:00:00', 'Emergency', 'Emergency Department', 'Acute decompensated congestive heart failure',   'Harmony Health O',    'Completed', 1, 'Stable, euvolaemic CHF'),
-- Patient 17: 1 admission; discharged WITHOUT surgery (Q3)
(21, 17, '2022-10-05 07:00:00', 'Urgent',    'Physician Referral',   'Suspected urinary tract infection, dysuria',     'Premier Care P',      'Completed', 7, 'Resolved UTI, symptom-free'),
-- Patient 18: 1 admission
(22, 18, '2023-11-10 09:00:00', 'Emergency', 'Emergency Department', 'Coronary artery disease workup, angina',         'Horizon Benefit Q',   'Completed', 1, 'Stable angina, optimised medically'),
-- Patient 19: 1 admission; ICU + AMI primary (Q8); patient is Deceased
(23, 19, '2022-05-08 11:00:00', 'Emergency', 'Emergency Department', 'STEMI, acute myocardial infarction',             'AllState Medical R',  'Completed', 8, 'Deceased — refractory cardiogenic shock');

-- ============================================================
-- 5. TriageAssessments  (one per admission, within 1 hour — Q1)
--    Multiple 'High' and 'Emergency' entries for Q1.
--    nurse_id references staff_id 4, 5, or 10 (nurses).
-- ============================================================
INSERT INTO TriageAssessments (triage_id, admission_id, nurse_id, assessment_datetime, blood_pressure, heart_rate, respiratory_rate, body_temperature, oxygen_saturation, pain_level, reported_symptoms, known_allergies, current_medications, triage_priority_level) VALUES
-- Adm 1 (P1) — within 20 min
(1,  1,  4,  '2020-01-10 09:20:00', '148/92', 98,  20, 37.1, 94, 6, 'Chest pain, mild dyspnoea',                     'Penicillin',       'Atenolol, Aspirin',              'High'),
-- Adm 2 (P1) — within 25 min
(2,  2,  5,  '2021-03-20 14:25:00', '160/100',112, 22, 37.4, 91, 8, 'Acute chest pain, diaphoresis, nausea',         'None known',       'Atenolol, Aspirin, Lisinopril',  'High'),
-- Adm 3 (P1) — within 35 min
(3,  3,  10, '2022-06-01 07:35:00', '158/96', 104, 26, 37.6, 88, 7, 'Severe dyspnoea, bilateral ankle oedema',       'Penicillin',       'Furosemide, Carvedilol',         'High'),
-- Adm 4 (P1) — within 30 min
(4,  4,  4,  '2023-09-05 11:30:00', '144/90', 102, 28, 37.8, 87, 6, 'Worsening cough, increased sputum, wheeze',     'None known',       'Salbutamol inhaler, Tiotropium',  'High'),
-- Adm 5 (P2) — within 20 min; Emergency
(5,  5,  5,  '2021-05-10 13:20:00', '96/62',  118, 24, 37.2, 96, 9, 'Left hip pain after fall, unable to bear weight','Sulfa drugs',     'Calcium, Vitamin D',             'Emergency'),
-- Adm 6 (P2) — elective, low priority
(6,  6,  10, '2022-11-01 10:20:00', '130/82', 78,  16, 36.8, 98, 2, 'Routine diabetes follow-up, polyuria',          'None known',       'Metformin, Sitagliptin',         'Low'),
-- Adm 7 (P3) — within 15 min; Emergency (Q1)
(7,  7,  4,  '2023-01-05 06:15:00', '80/50',  124, 30, 39.4, 84, 8, 'High fever, rigors, confusion, hypotension',    'None known',       'Aspirin',                        'Emergency'),
-- Adm 8 (P4) — within 20 min; Emergency (Q1)
(8,  8,  5,  '2023-04-01 08:20:00', '82/48',  130, 34, 38.9, 78, 9, 'Severe dyspnoea, hypoxia, cyanosis',            'Codeine',          'Salbutamol, Ipratropium',        'Emergency'),
-- Adm 9 (P5) — within 30 min; Medium
(9,  9,  10, '2022-08-15 10:30:00', '110/70', 96,  18, 37.0, 97, 4, 'Nausea, vomiting, dizziness, dry mouth',        'None known',       'None',                           'Medium'),
-- Adm 10 (P7) — within 25 min; High (Q1)
(10, 10, 4,  '2021-07-08 09:25:00', '140/88', 142, 20, 36.9, 95, 5, 'Rapid palpitations, lightheadedness',           'None known',       'Warfarin, Digoxin',              'High'),
-- Adm 11 (P7) — within 30 min; Medium
(11, 11, 5,  '2022-04-20 11:30:00', '138/86', 80,  16, 36.7, 97, 3, 'Fatigue, swollen ankles, reduced urine output', 'None known',       'Amlodipine, Warfarin',           'Medium'),
-- Adm 12 (P8) — elective
(12, 12, 10, '2023-02-10 14:35:00', '124/78', 72,  14, 36.6, 99, 3, 'Chronic knee pain, worsening on stairs',        'NSAIDs',           'Acetaminophen',                  'Low'),
-- Adm 13 (P9) — within 15 min; Emergency (Q1)
(13, 13, 4,  '2023-03-10 07:15:00', '72/44',  136, 26, 37.5, 88, 9, 'Crushing chest pain, ST elevation, diaphoresis','None known',       'Aspirin, Metoprolol',            'Emergency'),
-- Adm 14 (P10) — within 15 min; Emergency (Q1)
(14, 14, 5,  '2023-05-01 09:15:00', '78/46',  128, 28, 40.1, 82, 8, 'High fever, chills, hypotension, confusion',    'Penicillin',       'Levothyroxine',                  'Emergency'),
-- Adm 15 (P11) — within 25 min; Emergency (Q1, ongoing)
(15, 15, 10, '2024-01-15 08:25:00', '88/54',  120, 22, 37.8, 90, 8, 'Blunt chest trauma, rib pain, haemoptysis',     'None known',       'None',                           'Emergency'),
-- Adm 16 (P12) — within 10 min; Emergency (Q1)
(16, 16, 4,  '2023-06-20 02:10:00', '60/40',  0,   0,  36.2, 0,  10,'Cardiac arrest, pulseless, resuscitated by EMS','None known',       'Unknown',                        'Emergency'),
-- Adm 17 (P13) — within 20 min; Emergency (Q1)
(17, 17, 5,  '2022-12-01 06:20:00', '70/42',  130, 28, 37.3, 82, 9, 'STEMI, cardiogenic shock, profound hypotension','Aspirin',          'Nitrates',                       'Emergency'),
-- Adm 18 (P14) — within 25 min; Emergency (Q1)
(18, 18, 10, '2023-07-10 10:25:00', '90/60',  118, 24, 37.2, 90, 8, 'Typical chest pain, troponin rise, ST changes', 'None known',       'Ramipril, Atorvastatin',         'Emergency'),
-- Adm 19 (P15) — within 40 min; Medium
(19, 19, 4,  '2023-08-05 08:40:00', '118/76', 98,  22, 39.1, 93, 5, 'Fever, productive cough, pleuritic chest pain', 'None known',       'Azithromycin',                   'Medium'),
-- Adm 20 (P16) — within 20 min; High (Q1)
(20, 20, 5,  '2023-09-15 15:20:00', '152/96', 108, 26, 37.6, 89, 7, 'Progressive dyspnoea, orthopnoea, oedema',      'Amoxicillin',      'Furosemide, Bisoprolol',         'High'),
-- Adm 21 (P17) — within 30 min; Low
(21, 21, 10, '2022-10-05 07:30:00', '126/80', 74,  16, 37.2, 98, 4, 'Burning on urination, frequency, mild fever',   'None known',       'None',                           'Low'),
-- Adm 22 (P18) — within 25 min; High (Q1)
(22, 22, 4,  '2023-11-10 09:25:00', '146/94', 96,  18, 37.0, 94, 6, 'Exertional chest tightness, stable angina',     'None known',       'Aspirin, Nitroglycerin PRN',     'High'),
-- Adm 23 (P19) — within 30 min; Emergency (Q1)
(23, 23, 5,  '2022-05-08 11:30:00', '68/40',  138, 30, 37.8, 80, 10,'STEMI, acute onset, cardiogenic shock',         'Codeine',          'None',                           'Emergency');

-- ============================================================
-- 6. UnitStays  (32 stays across key admissions)
--    Q5 : ICU stay ≥7 days  — stay_id 7  (Adm 7,  ICU, 11 days)
--                           — stay_id 16 (Adm 13, CCU,  8 days)
--    Q7 : ED → ICU/CCU same admission — Adm 8 (stays 9→10), Adm 13 (stays 15→16), Adm 17 (stays 21→22)
--    Q10: Surgery before ICU/CCU entry — Adm 8 (surgery SP3 at 05:00, ICU entry at 08:00)
--    Q8 : ICU/CCU admissions with AMI  — Adm 13 CCU, Adm 17 ICU, Adm 18 ICU, Adm 23 ICU
--    attending_staff_id references Staff (physicians/surgeons: 1-3, 7-9)
-- ============================================================
INSERT INTO UnitStays (stay_id, admission_id, attending_staff_id, unit_type, ward_name, room_number, bed_number, entry_datetime, exit_datetime, transfer_reason) VALUES
-- Adm 1 (P1): General Ward
(1,  1,  1, 'General Ward', 'Cardiology Ward 2',    'C201', 'B-04', '2020-01-10 09:30:00', '2020-01-15 12:00:00', NULL),
-- Adm 2 (P1): General Ward
(2,  2,  2, 'General Ward', 'Cardiology Ward 2',    'C204', 'B-02', '2021-03-20 15:00:00', '2021-03-28 09:00:00', NULL),
-- Adm 3 (P1): General Ward
(3,  3,  1, 'General Ward', 'Cardiology Ward 3',    'C308', 'B-01', '2022-06-01 08:00:00', '2022-06-10 14:00:00', NULL),
-- Adm 4 (P1): General Ward
(4,  4,  7, 'General Ward', 'Respiratory Ward 1',   'R102', 'B-03', '2023-09-05 12:00:00', '2023-09-12 07:00:00', NULL),
-- Adm 5 (P2): General Ward
(5,  5,  3, 'General Ward', 'Orthopaedic Ward 1',   'O110', 'B-05', '2021-05-10 14:00:00', '2021-05-18 13:00:00', NULL),
-- Adm 6 (P2): General Ward
(6,  6,  7, 'General Ward', 'Endocrinology Ward',   'E205', 'B-02', '2022-11-01 11:00:00', '2022-11-07 10:00:00', NULL),
-- Adm 7 (P3): ICU (11 days — Q5), then General Ward
(7,  7,  2, 'ICU',          'Medical ICU',          'ICU-1','B-03', '2023-01-05 07:00:00', '2023-01-16 08:00:00', 'Sepsis with multi-organ dysfunction — ICU admission'),
(8,  7,  1, 'General Ward', 'General Medicine W4',  'M402', 'B-01', '2023-01-16 08:30:00', '2023-01-20 12:00:00', 'Downgraded from ICU after clinical improvement'),
-- Adm 8 (P4): ED → ICU (Q7); surgery at 05:00, ICU entry at 08:00 (Q10)
(9,  8,  4, 'ED',           'Emergency Department', 'ED-08','B-08', '2023-04-01 08:15:00', '2023-04-02 04:00:00', 'Initial stabilisation in ED'),
(10, 8,  2, 'ICU',          'Medical ICU',          'ICU-2','B-01', '2023-04-02 08:00:00', '2023-04-14 10:00:00', 'Transferred post-surgery for ventilatory support'),
-- Adm 9 (P5): General Ward — no surgery (Q3)
(11, 9,  7, 'General Ward', 'General Medicine W2',  'M210', 'B-06', '2022-08-15 11:00:00', '2022-08-20 09:00:00', NULL),
-- Adm 10 (P7): General Ward
(12, 10, 8, 'General Ward', 'Cardiology Ward 1',    'C103', 'B-07', '2021-07-08 10:00:00', '2021-07-15 12:00:00', NULL),
-- Adm 11 (P7): General Ward
(13, 11, 1, 'General Ward', 'Renal Medicine W1',    'R104', 'B-02', '2022-04-20 12:00:00', '2022-04-25 13:00:00', NULL),
-- Adm 12 (P8): General Ward — no radiology (Q11)
(14, 12, 7, 'General Ward', 'Orthopaedic Ward 2',   'O214', 'B-03', '2023-02-10 15:00:00', '2023-02-14 08:00:00', NULL),
-- Adm 13 (P9): ED → CCU (8 days — Q5, Q7, Q8), then General Ward
(15, 13, 5, 'ED',           'Emergency Department', 'ED-02','B-02', '2023-03-10 07:15:00', '2023-03-10 10:00:00', 'STEMI confirmed — transfer to CCU for monitoring'),
(16, 13, 8, 'CCU',          'Cardiac Care Unit',    'CCU-1','B-04', '2023-03-10 10:30:00', '2023-03-18 12:00:00', 'STEMI with haemodynamic instability'),
(17, 13, 1, 'General Ward', 'Cardiology Ward 2',    'C206', 'B-08', '2023-03-18 13:00:00', '2023-03-22 13:00:00', 'Downgraded from CCU, stable haemodynamics'),
-- Adm 14 (P10): General Ward (sepsis — keyword in discharge note Q12)
(18, 14, 2, 'General Ward', 'General Medicine W3',  'M301', 'B-05', '2023-05-01 10:00:00', '2023-05-08 09:00:00', NULL),
-- Adm 15 (P11): ED — ongoing, exit NULL
(19, 15, 5, 'ED',           'Emergency Department', 'ED-12','B-12', '2024-01-15 08:30:00', NULL,                  'Trauma evaluation in progress'),
-- Adm 16 (P12): General Ward (post-cardiac arrest)
(20, 16, 8, 'General Ward', 'Cardiology Ward 1',    'C108', 'B-01', '2023-06-20 03:00:00', '2023-06-23 08:00:00', NULL),
-- Adm 17 (P13): ED → ICU (Q7, Q8) → General Ward; patient deceased
(21, 17, 4, 'ED',           'Emergency Department', 'ED-05','B-05', '2022-12-01 06:15:00', '2022-12-01 09:00:00', 'STEMI with cardiogenic shock — transfer to ICU'),
(22, 17, 8, 'ICU',          'Cardiac ICU',          'ICU-4','B-02', '2022-12-01 09:30:00', '2022-12-11 12:00:00', 'Cardiogenic shock requiring inotropic support'),
(23, 17, 1, 'General Ward', 'Palliative Care W1',   'P101', 'B-01', '2022-12-11 13:00:00', '2022-12-12 12:00:00', 'Transferred to palliative care, end-of-life plan'),
-- Adm 18 (P14): ICU (Q8) → CCU (stay 32, Q16) → General Ward
(24, 18, 8, 'ICU',          'Cardiac ICU',          'ICU-3','B-06', '2023-07-10 11:00:00', '2023-07-18 10:00:00', 'NSTEMI with haemodynamic compromise'),
(25, 18, 2, 'General Ward', 'Cardiology Ward 3',    'C311', 'B-04', '2023-07-18 11:00:00', '2023-07-20 13:00:00', 'Stable for step-down to general ward'),
-- Adm 19 (P15): General Ward
(26, 19, 7, 'General Ward', 'Respiratory Ward 2',   'R208', 'B-05', '2023-08-05 09:00:00', '2023-08-09 10:00:00', NULL),
-- Adm 20 (P16): General Ward
(27, 20, 1, 'General Ward', 'Cardiology Ward 3',    'C312', 'B-07', '2023-09-15 16:00:00', '2023-09-19 09:00:00', NULL),
-- Adm 21 (P17): General Ward — no surgery (Q3)
(28, 21, 7, 'General Ward', 'General Medicine W1',  'M101', 'B-04', '2022-10-05 08:00:00', '2022-10-08 12:00:00', NULL),
-- Adm 22 (P18): General Ward
(29, 22, 1, 'General Ward', 'Cardiology Ward 1',    'C115', 'B-02', '2023-11-10 10:00:00', '2023-11-15 11:00:00', NULL),
-- Adm 23 (P19): ICU (Q8) → General Ward; patient deceased
(30, 23, 8, 'ICU',          'Cardiac ICU',          'ICU-5','B-03', '2022-05-08 12:00:00', '2022-05-14 10:00:00', 'Massive STEMI, cardiogenic shock'),
(31, 23, 1, 'General Ward', 'Palliative Care W1',   'P102', 'B-02', '2022-05-14 11:00:00', '2022-05-15 14:00:00', 'End-of-life care after refractory cardiogenic shock'),
-- Adm 18 (P14): CCU monitoring between ICU and General Ward (Q16)
(32, 18, 8, 'CCU',          'Cardiac Care Unit',    'CCU-2','B-01', '2023-07-18 10:00:00', '2023-07-18 11:00:00', 'Cardiac monitoring after ICU before transfer to general ward');

-- ============================================================
-- 7. DiagnosticOrder  (8 orders)
--    All requested_date_time are within the parent admission window.
-- ============================================================
INSERT INTO DiagnosticOrder (order_id, admission_id, ordering_doctor_id, requested_date_time, reason_for_examination, priority, order_status) VALUES
-- Adm 5 (P2, hip fracture): pre-op chest X-Ray
(1, 5,  3, '2021-05-10 15:00:00', 'Pre-operative chest clearance for ORIF',                'Urgent',  'Completed'),
-- Adm 10 (P7, atrial fibrillation): two imaging orders
(2, 10, 8, '2021-07-08 11:00:00', 'Chest X-Ray — exclude pulmonary congestion',            'Routine', 'Completed'),
(3, 10, 8, '2021-07-10 09:00:00', 'Echocardiogram — assess left ventricular function',     'Routine', 'Completed'),
-- Adm 11 (P7, CKD): renal ultrasound
(4, 11, 1, '2022-04-20 14:00:00', 'Renal ultrasound — assess kidney size and morphology',  'Routine', 'Completed'),
-- Adm 13 (P9, STEMI/CCU): chest X-Ray post-PCI
(5, 13, 8, '2023-03-10 09:00:00', 'Chest X-Ray — assess pulmonary oedema post-STEMI',      'Urgent',  'Completed'),
-- Adm 17 (P13, STEMI/ICU): chest X-Ray
(6, 17, 8, '2022-12-01 08:00:00', 'Portable chest X-Ray — assess cardiomegaly',            'Urgent',  'Completed'),
-- Adm 18 (P14, NSTEMI/ICU): CT coronary angiography
(7, 18, 8, '2023-07-10 12:00:00', 'CT coronary angiography — define coronary anatomy',     'Urgent',  'Completed'),
-- Adm 23 (P19, STEMI/ICU): chest X-Ray
(8, 23, 8, '2022-05-08 14:00:00', 'Portable chest X-Ray — pulmonary oedema assessment',    'Urgent',  'Completed');

-- ============================================================
-- 8. DiagnosticExamination  (8 radiology examination records, one per order)
--    All of type 'RadiologyExamination' per CHECK constraint.
-- ============================================================
INSERT INTO DiagnosticExamination (examination_id, examination_type, order_id) VALUES
(1, 'RadiologyExamination', 1),
(2, 'RadiologyExamination', 2),
(3, 'RadiologyExamination', 3),
(4, 'RadiologyExamination', 4),
(5, 'RadiologyExamination', 5),
(6, 'RadiologyExamination', 6),
(7, 'RadiologyExamination', 7),
(8, 'RadiologyExamination', 8);

-- ============================================================
-- 9. RadiologyExamination  (8 exams; exam_id = examination_id)
--    examined_datetime is within each admission's window.
--    technician_id = 6 (Rachel Kim, Radiology Technician).
-- ============================================================
INSERT INTO RadiologyExamination (exam_id, technician_id, examined_datetime, examination_type, body_area, exam_status, image_url, report) VALUES
-- Exam 1 — Adm 5, day after admission (within 2021-05-10 to 2021-05-18)
(1, 6, '2021-05-11 09:00:00', 'Chest X-Ray',             'Thorax',        'Completed', 'img/rx/00001.dcm', 'Bilateral lung fields clear. Cardiothoracic ratio normal. No acute cardiopulmonary pathology identified. Suitable for general anaesthesia.'),
-- Exam 2 — Adm 10 (2021-07-08 to 2021-07-15)
(2, 6, '2021-07-09 10:00:00', 'Chest X-Ray',             'Thorax',        'Completed', 'img/rx/00002.dcm', 'Mild cardiomegaly. No pulmonary oedema. Cardiac silhouette slightly enlarged — correlate clinically with echocardiogram.'),
-- Exam 3 — Adm 10, second exam
(3, 6, '2021-07-11 11:00:00', 'Echocardiogram',          'Heart',         'Completed', 'img/rx/00003.dcm', 'Ejection fraction 48%. Mild diastolic dysfunction. No pericardial effusion. Left atrial dilatation consistent with chronic atrial fibrillation.'),
-- Exam 4 — Adm 11 (2022-04-20 to 2022-04-25)
(4, 6, '2022-04-21 09:00:00', 'Renal Ultrasound',        'Abdomen/Renal', 'Completed', 'img/rx/00004.dcm', 'Bilateral kidneys reduced in size (right 9.2 cm, left 9.0 cm). Increased cortical echogenicity bilaterally consistent with chronic renal parenchymal disease.'),
-- Exam 5 — Adm 13 (2023-03-10 to 2023-03-22); within CCU stay
(5, 6, '2023-03-11 08:00:00', 'Chest X-Ray',             'Thorax',        'Completed', 'img/rx/00005.dcm', 'Cardiomegaly. Bilateral perihilar haziness consistent with pulmonary oedema. Small bilateral pleural effusions. Findings consistent with acute decompensated heart failure post-STEMI.'),
-- Exam 6 — Adm 17 (2022-12-01 to 2022-12-12); day 2 of ICU
(6, 6, '2022-12-02 09:00:00', 'Portable Chest X-Ray',   'Thorax',        'Completed', 'img/rx/00006.dcm', 'Severe cardiomegaly. Bilateral pulmonary oedema. Endotracheal tube in situ, tip 4 cm above carina. Central venous catheter tip at right atrium junction.'),
-- Exam 7 — Adm 18 (2023-07-10 to 2023-07-20); day 2
(7, 6, '2023-07-11 10:00:00', 'CT Coronary Angiography','Thorax/Cardiac', 'Completed', 'img/rx/00007.dcm', 'Significant stenosis of left anterior descending artery (80%). Moderate stenosis of right coronary artery (60%). Findings consistent with multi-vessel coronary artery disease.'),
-- Exam 8 — Adm 23 (2022-05-08 to 2022-05-15); day 2 of ICU
(8, 6, '2022-05-09 09:00:00', 'Portable Chest X-Ray',   'Thorax',        'Completed', 'img/rx/00008.dcm', 'Gross cardiomegaly. Severe bilateral pulmonary oedema. Intra-aortic balloon pump shadow noted. Pulmonary artery catheter in right pulmonary artery.');

-- ============================================================
-- 10. SurgicalProcedures  (7 procedures across 6 admissions)
--     Q3 : Admissions 9, 11, 12, 19, 20, 21 have NO procedures.
--     Q4 : Adm 5 has both radiology (exam 1) AND surgery (proc 1).
--     Q10: Adm 8 procedure at 05:00; ICU entry (stay_id 10) at 08:00 → surgery BEFORE ICU.
--     All procedure_date_time are strictly within the admission window.
-- ============================================================
INSERT INTO SurgicalProcedures (procedure_id, admission_id, procedure_name, procedure_date_time) VALUES
-- Proc 1 — Adm 5 (P2, 2021-05-10 → 2021-05-18); Q4: radiology + surgery same admission
(1, 5,  'Open Reduction and Internal Fixation — Left Femoral Neck',        '2021-05-12 10:00:00'),
-- Proc 2 — Adm 7 (P3, 2023-01-05 → 2023-01-20); during ICU
(2, 7,  'Chest Drain Insertion — Right-Sided Pleural Effusion',            '2023-01-07 09:00:00'),
-- Proc 3 — Adm 8 (P4, 2023-04-01 → 2023-04-14); Q10: surgery at 05:00, ICU entry at 08:00
(3, 8,  'Emergency Bronchoscopy and Airway Lavage',                        '2023-04-02 05:00:00'),
-- Proc 4 — Adm 13 (P9, 2023-03-10 → 2023-03-22); within CCU
(4, 13, 'Percutaneous Coronary Intervention — Left Anterior Descending',   '2023-03-11 14:00:00'),
-- Proc 5 — Adm 17 (P13, 2022-12-01 → 2022-12-12); within ICU
(5, 17, 'Coronary Artery Bypass Grafting — Emergency (×2 vessels)',        '2022-12-03 09:00:00'),
-- Proc 6 — Adm 18 (P14, 2023-07-10 → 2023-07-20); within ICU
(6, 18, 'Percutaneous Coronary Intervention — LAD and RCA',                '2023-07-12 10:00:00'),
-- Proc 7 — Adm 22 (P18, 2023-11-10 → 2023-11-15)
(7, 22, 'Diagnostic Cardiac Catheterisation',                              '2023-11-12 11:00:00');

-- ============================================================
-- 11. Diagnosis  (30 records — all completed admissions get ≥1 Primary)
--     Q8 : ICD9 '410.90' is the Primary diagnosis for ICU/CCU admissions
--          13 (CCU), 17 (ICU), 18 (ICU), 23 (ICU) — 4 occurrences.
--     diagnosing_doctor_id references Staff (physicians: 1, 2, 7, 8).
--     diagnosis_datetime is within the admission window.
-- ============================================================
INSERT INTO Diagnosis (diagnosis_id, admission_id, icd9_code, diagnosing_doctor_id, diagnosis_datetime, diagnosis_type) VALUES
-- ---- PRIMARY DIAGNOSES (one per completed admission) ----
(1,  1,  '486',    1, '2020-01-10 11:00:00', 'Primary'),   -- Adm 1  : Pneumonia
(2,  2,  '410.90', 2, '2021-03-20 16:00:00', 'Primary'),   -- Adm 2  : AMI
(3,  3,  '428.0',  1, '2022-06-01 10:00:00', 'Primary'),   -- Adm 3  : CHF
(4,  4,  '491.21', 7, '2023-09-05 13:00:00', 'Primary'),   -- Adm 4  : COPD exacerbation
(5,  5,  '820.8',  3, '2021-05-10 15:00:00', 'Primary'),   -- Adm 5  : Femoral neck fracture
(6,  6,  '250.00', 7, '2022-11-01 12:00:00', 'Primary'),   -- Adm 6  : Diabetes mellitus
(7,  7,  '038.9',  2, '2023-01-05 08:00:00', 'Primary'),   -- Adm 7  : Septicemia
(8,  8,  '518.81', 2, '2023-04-01 10:00:00', 'Primary'),   -- Adm 8  : Acute resp. failure
(9,  9,  '276.51', 7, '2022-08-15 12:00:00', 'Primary'),   -- Adm 9  : Dehydration (no surg — Q3)
(10, 10, '427.31', 8, '2021-07-08 11:00:00', 'Primary'),   -- Adm 10 : Atrial fibrillation
(11, 11, '585.9',  1, '2022-04-20 13:00:00', 'Primary'),   -- Adm 11 : CKD
(12, 12, '715.96', 7, '2023-02-10 16:00:00', 'Primary'),   -- Adm 12 : Osteoarthritis knee
(13, 13, '410.90', 8, '2023-03-10 08:00:00', 'Primary'),   -- Adm 13 : AMI — CCU (Q8)
(14, 14, '038.9',  2, '2023-05-01 11:00:00', 'Primary'),   -- Adm 14 : Septicemia
(15, 16, '428.0',  8, '2023-06-20 04:00:00', 'Primary'),   -- Adm 16 : CHF
(16, 17, '410.90', 8, '2022-12-01 07:00:00', 'Primary'),   -- Adm 17 : AMI — ICU (Q8)
(17, 18, '410.90', 8, '2023-07-10 11:00:00', 'Primary'),   -- Adm 18 : AMI — ICU (Q8)
(18, 19, '486',    7, '2023-08-05 10:00:00', 'Primary'),   -- Adm 19 : Pneumonia
(19, 20, '428.0',  1, '2023-09-15 17:00:00', 'Primary'),   -- Adm 20 : CHF
(20, 21, '599.0',  7, '2022-10-05 09:00:00', 'Primary'),   -- Adm 21 : UTI (no surg — Q3)
(21, 22, '414.01', 1, '2023-11-10 11:00:00', 'Primary'),   -- Adm 22 : CAD
(22, 23, '410.90', 8, '2022-05-08 13:00:00', 'Primary'),   -- Adm 23 : AMI — ICU (Q8)
-- ---- SECONDARY DIAGNOSES (comorbidities) ----
(23, 1,  '401.9',  1, '2020-01-10 14:00:00', 'Secondary'), -- Adm 1  : Essential hypertension
(24, 3,  '414.01', 1, '2022-06-02 09:00:00', 'Secondary'), -- Adm 3  : Underlying CAD
(25, 7,  '518.81', 2, '2023-01-06 07:00:00', 'Secondary'), -- Adm 7  : Acute resp. failure complicating sepsis
(26, 13, '427.31', 8, '2023-03-11 10:00:00', 'Secondary'), -- Adm 13 : New-onset AF post-STEMI
(27, 17, '428.0',  8, '2022-12-02 08:00:00', 'Secondary'), -- Adm 17 : Acute CHF complicating STEMI
(28, 18, '401.9',  8, '2023-07-11 09:00:00', 'Secondary'), -- Adm 18 : Hypertension
(29, 23, '428.0',  8, '2022-05-09 08:00:00', 'Secondary'), -- Adm 23 : Acute CHF complicating STEMI
(30, 14, '401.9',  2, '2023-05-02 08:00:00', 'Secondary'); -- Adm 14 : Hypertension comorbidity

-- ============================================================
-- 12. ClinicalNote  (15 notes across key admissions)
--     Q12: note_id 10 (Adm 14) and note_id 2 (Adm 7) are Discharge
--          Summaries containing the word "SEPSIS".
--          note_id 8 (Adm 13) is a Discharge Summary containing
--          the word "READMISSION".
--     creation_datetime is within the admission window.
-- ============================================================
-- Structured initial-assessment details are populated for Emergency Assessments.
-- Other note types leave these fields NULL when not separately recorded.
INSERT INTO ClinicalNote (note_id, admission_id, author_staff_id, note_type, creation_datetime, note_content, planned_examinations, symptoms, physical_examination, initial_findings, suspected_condition, initial_treatment_plan) VALUES
-- Adm 7 (P3, Sepsis, ICU)
(1,  7,  4, 'Emergency Assessment',
    '2023-01-05 07:00:00',
    'Patient is a 77-year-old male presenting with altered mental status, fever 39.4C, hypotension (MAP 48), and tachycardia. Suspected source is pulmonary. Blood cultures drawn x2. IV broad-spectrum antibiotics initiated (Piperacillin-Tazobactam). Patient intubated for airway protection. ICU admission arranged.',
    'Blood cultures, urinalysis, CXR, CT Thorax',
    'Altered mental status and fever', 'Fever 39.4C, hypotension and tachycardia', 'Mean arterial pressure 48; suspected pulmonary source', 'Sepsis', 'IV antibiotics, airway protection and ICU admission'),
(2,  7,  2, 'Discharge Summary',
    '2023-01-20 13:00:00',
    'DISCHARGE SUMMARY — SEPSIS WITH MULTI-ORGAN DYSFUNCTION. Patient admitted with gram-negative SEPSIS complicated by acute respiratory failure requiring mechanical ventilation for 9 days. Cultures grew Klebsiella pneumoniae (ESBL). De-escalated to Meropenem per sensitivity. Gradual clinical recovery. SEPSIS resolved by day 10. Patient weaned from ventilator and transferred to general ward. Discharged home with oral antibiotics and GP follow-up in 2 weeks. Advised to seek immediate care for any recurrence of fever, rigors, or hypotension. Risk of READMISSION is elevated given recent ICU stay.',
    NULL,
    NULL, NULL, NULL, NULL, NULL),
-- Adm 8 (P4, Respiratory failure, ED→ICU, surgery before ICU)
(3,  8,  5, 'Emergency Assessment',
    '2023-04-01 08:30:00',
    'Patient is a 70-year-old female presenting with acute hypoxic respiratory failure. SpO2 78% on room air. GCS 13. Trachea central. Bilateral crepitations on auscultation. Non-invasive ventilation commenced in ED. Bronchoscopy arranged. ICU bed requested.',
    'ABG, CXR, CT Thorax, Bronchoscopy',
    'Acute breathing difficulty', 'Central trachea and bilateral crepitations', 'SpO2 78% on room air; GCS 13', 'Acute hypoxic respiratory failure', 'Non-invasive ventilation, bronchoscopy and ICU admission'),
(4,  8,  2, 'Progress Note',
    '2023-04-05 08:00:00',
    'Day 4 ICU — Patient remains intubated and sedated. Ventilator settings: FiO2 0.45, PEEP 8. Chest physiotherapy twice daily. Blood cultures negative. Renal function stable. Continue current management.',
    'Daily CXR, repeat ABG, renal panel',
    NULL, NULL, NULL, NULL, NULL),
(5,  8,  2, 'Discharge Summary',
    '2023-04-14 11:00:00',
    'DISCHARGE SUMMARY — ACUTE RESPIRATORY FAILURE. Patient admitted with hypoxic respiratory failure secondary to diffuse alveolar damage. Emergency bronchoscopy performed prior to ICU admission. Patient ventilated for 10 days, successfully extubated on day 11. Transferred to general ward day 13. Discharged home on supplemental oxygen. Follow-up with respiratory physician in 4 weeks.',
    NULL,
    NULL, NULL, NULL, NULL, NULL),
-- Adm 13 (P9, STEMI/CCU)
(6,  13, 5, 'Emergency Assessment',
    '2023-03-10 07:30:00',
    'Patient is a 67-year-old male presenting with severe crushing chest pain radiating to jaw, diaphoresis, and hypotension. ECG confirms anterior STEMI. Aspirin and clopidogrel loaded. Cardiac catheterisation lab activated. Patient transferred directly to CCU.',
    'ECG serial, troponin serial, CXR, echocardiogram, coronary angiography',
    'Crushing chest pain radiating to jaw and diaphoresis', 'Hypotension', 'Anterior ST elevation on ECG', 'Anterior STEMI', 'Aspirin, clopidogrel, cardiac catheterisation and CCU admission'),
(7,  13, 8, 'Progress Note',
    '2023-03-14 09:00:00',
    'Day 4 CCU — Post-PCI. LAD successfully stented. Haemodynamics stable. Ejection fraction on echo 40%. IV diuretics for pulmonary oedema. Patient ambulatory in corridor today. Echo repeated — EF improved to 44%. Cautious optimism for step-down to general ward in 4 days.',
    'Repeat echo, stress test prior to discharge',
    NULL, NULL, NULL, NULL, NULL),
(8,  13, 1, 'Discharge Summary',
    '2023-03-22 14:00:00',
    'DISCHARGE SUMMARY — STEMI WITH CCU ADMISSION. Patient admitted with anterior STEMI, cardiogenic compromise, managed with primary PCI to LAD. 8-day CCU stay. Ejection fraction on discharge 44%. Discharged on dual antiplatelet therapy, beta-blocker, ACE inhibitor, and statin. Cardiac rehabilitation referral made. Patient counselled on modifiable risk factors. Risk of READMISSION for heart failure is significant given reduced EF. READMISSION precautions discussed and written plan provided. Follow-up with cardiology in 6 weeks.',
    NULL,
    NULL, NULL, NULL, NULL, NULL),
-- Adm 14 (P10, Septicemia — Q12 keyword "SEPSIS")
(9,  14, 5, 'Emergency Assessment',
    '2023-05-01 09:30:00',
    'Patient is a 44-year-old female presenting with fever 40.1C, rigors, hypotension MAP 42, and confusion. qSOFA score 3. Blood cultures x2 drawn. Serum lactate 4.2 mmol/L. Meets Sepsis-3 criteria for septic shock. IV Piperacillin-Tazobactam commenced within 45 minutes of arrival. IV fluid resuscitation initiated.',
    'Blood cultures, urine culture, procalcitonin, CBC, CMP, CXR, CT abdomen',
    'Fever, rigors and confusion', 'Temperature 40.1C and hypotension', 'Mean arterial pressure 42; lactate 4.2 mmol/L; qSOFA 3', 'Septic shock', 'IV antibiotics and IV fluid resuscitation'),
(10, 14, 2, 'Discharge Summary',
    '2023-05-08 10:00:00',
    'DISCHARGE SUMMARY — SEPTIC SHOCK (SEPSIS-3). Patient presented in SEPSIS-3-defined septic shock secondary to gram-positive bacteraemia (Staphylococcus aureus bacteraemia, MSSA). Initial lactate 4.2 mmol/L, corrected within 6 hours of aggressive resuscitation. SEPSIS source identified as infected peripherally inserted central catheter (PICC line) from prior outpatient treatment. PICC removed. Vancomycin commenced then de-escalated to oxacillin per sensitivity. Total 7-day antibiotic course completed. Patient haemodynamically stable at discharge. Community SEPSIS education provided. READMISSION risk stratification: intermediate. Follow-up with infectious disease in 2 weeks and GP in 1 week. Patient instructed to return immediately if fever >38.5C, rigors, or haemodynamic instability develop — early SEPSIS warning signs reviewed.',
    NULL,
    NULL, NULL, NULL, NULL, NULL),
-- Adm 17 (P13, STEMI/ICU — deceased)
(11, 17, 8, 'Discharge Summary',
    '2022-12-12 13:00:00',
    'DISCHARGE SUMMARY — STEMI WITH CARDIOGENIC SHOCK. Patient admitted in cardiogenic shock secondary to extensive anterior STEMI. Emergency CABG performed on day 3. Post-operative course complicated by refractory low cardiac output, acute kidney injury, and ventilator-associated pneumonia. Despite maximal therapy including inotropic support and intra-aortic balloon pump, patient deteriorated. Goals of care discussion held with family on day 9. Patient transitioned to comfort measures. Died peacefully on 2022-12-12 at 14:22. Cause of death: Cardiogenic shock secondary to acute myocardial infarction. Death certificate completed.',
    NULL,
    NULL, NULL, NULL, NULL, NULL),
-- Adm 18 (P14, NSTEMI/ICU)
(12, 18, 8, 'Discharge Summary',
    '2023-07-20 14:00:00',
    'DISCHARGE SUMMARY — NSTEMI WITH ICU ADMISSION. Patient admitted with NSTEMI and haemodynamic compromise. CT coronary angiography identified multi-vessel disease. Staged PCI performed on day 2 (LAD and RCA). ICU stay 8 days. Ejection fraction 52% at discharge. Started on dual antiplatelet therapy, statin, ACE inhibitor, and beta-blocker. Cardiac rehabilitation arranged. Follow-up cardiology appointment booked in 4 weeks.',
    NULL,
    NULL, NULL, NULL, NULL, NULL),
-- Adm 1 (P1, Pneumonia)
(13, 1,  4, 'Discharge Summary',
    '2020-01-15 13:00:00',
    'DISCHARGE SUMMARY — COMMUNITY-ACQUIRED PNEUMONIA. Patient presented with cough, fever, and pleuritic chest pain. CXR confirmed right lower lobe consolidation. Treated with IV ceftriaxone and azithromycin for 5 days then stepped down to oral amoxicillin/clavulanate. Clinically resolved. Discharged home. Follow-up chest X-Ray in 6 weeks to confirm resolution.',
    NULL,
    NULL, NULL, NULL, NULL, NULL),
-- Adm 5 (P2, Hip fracture — Q4 radiology+surgery)
(14, 5,  3, 'Discharge Summary',
    '2021-05-18 14:00:00',
    'DISCHARGE SUMMARY — LEFT FEMORAL NECK FRACTURE. Patient underwent successful ORIF of left femoral neck fracture on day 2. Pre-operative CXR was clear. Anaesthesia: general. Post-operative recovery uncomplicated. Weight-bearing as tolerated with physiotherapy. DVT prophylaxis with enoxaparin for 4 weeks. Discharged to rehabilitation facility. Follow-up with orthopaedics in 6 weeks.',
    NULL,
    NULL, NULL, NULL, NULL, NULL),
-- Adm 23 (P19, STEMI/ICU — deceased)
(15, 23, 8, 'Discharge Summary',
    '2022-05-15 15:00:00',
    'DISCHARGE SUMMARY — STEMI WITH FATAL CARDIOGENIC SHOCK. Patient admitted with massive anterior STEMI and immediate cardiogenic shock (MAP 38 on arrival). Primary PCI attempted; however, extensive territory involved with TIMI 0 flow pre-procedure. Intra-aortic balloon pump inserted. Inotropic support escalated without haemodynamic improvement. On day 6, multidisciplinary team and family consensus reached for comfort-focused care. Patient died on 2022-05-15 at 16:34. Cause of death: Refractory cardiogenic shock secondary to acute myocardial infarction. Autopsy declined by family.',
    NULL,
    NULL, NULL, NULL, NULL, NULL);

-- ============================================================
-- 13. DischargeRecords  (22 records — one per COMPLETED admission)
--     Adm 15 (Active/ongoing) has NO record → satisfies 1:1 integrity.
--     All discharge_datetime values are after their admission_datetime.
--     P13 (Adm 17) and P19 (Adm 23) → discharge_destination = 'Expired'.
-- ============================================================
INSERT INTO DischargeRecords (discharge_id, admission_id, discharging_physician_id, discharge_datetime, discharge_destination, condition_at_discharge, prescribed_medications, followup_instructions, followup_appointments) VALUES
(1,  1,  1,  '2020-01-15 14:00:00', 'Home',             'Stable, resolved pneumonia',              'Amoxicillin/Clavulanate 875mg BD x5d, Paracetamol PRN',                                           'Rest, hydration, return if dyspnoea worsens',                 'GP in 1 week; CXR repeat in 6 weeks'),
(2,  2,  2,  '2021-03-28 11:00:00', 'Home',             'Stable post-AMI, good recovery',          'Aspirin 100mg OD, Clopidogrel 75mg OD, Atenolol 50mg OD, Lisinopril 10mg OD, Atorvastatin 40mg', 'No heavy exertion; daily weight monitoring; low-sodium diet',  'Cardiology in 4 weeks; GP in 1 week'),
(3,  3,  1,  '2022-06-10 16:00:00', 'Home',             'Stable, euvolaemic at discharge',         'Furosemide 40mg OD, Carvedilol 25mg BD, Ramipril 5mg OD, Spironolactone 25mg OD',                  'Daily weight; fluid restriction 1.5L/day; low-salt diet',     'Cardiology in 2 weeks; GP in 1 week'),
(4,  4,  7,  '2023-09-12 09:00:00', 'Home',             'Improved, stable COPD',                   'Salbutamol inhaler PRN, Tiotropium inhaler OD, Prednisolone 30mg OD x5d, Doxycycline 100mg BD x5d','Smoking cessation counselling; avoid cold air exposure',       'Respiratory clinic in 3 weeks; GP in 1 week'),
(5,  5,  3,  '2021-05-18 15:00:00', 'Rehabilitation',   'Stable post-ORIF, mobilising with aid',   'Enoxaparin 40mg SC OD x4wk, Paracetamol 1g QID, Ibuprofen 400mg TDS with food',                   'Non-weight bearing left hip initially; physio daily',          'Orthopaedics in 6 weeks; GP in 2 weeks'),
(6,  6,  7,  '2022-11-07 12:00:00', 'Home',             'Stable, diabetes better controlled',      'Metformin 1000mg BD, Sitagliptin 100mg OD, Insulin Glargine 14u nocte',                           'Low-carbohydrate diet; daily blood glucose monitoring',        'Endocrinology in 6 weeks; dietitian referral'),
(7,  7,  2,  '2023-01-20 14:00:00', 'Home',             'Recovered from sepsis, fully alert',      'Co-Amoxiclav 625mg TDS x5d, Omeprazole 20mg OD',                                                 'Complete antibiotic course; return if fever recurs',           'Respiratory clinic in 2 weeks; GP in 1 week'),
(8,  8,  2,  '2023-04-14 12:00:00', 'Home',             'Stable, home O2 arranged',                'Salbutamol PRN, Prednisolone taper, Supplemental O2 2L/min',                                      'Pulmonary rehab referral; daily SpO2 monitoring',              'Respiratory clinic in 3 weeks; GP in 1 week'),
(9,  9,  7,  '2022-08-20 11:00:00', 'Home',             'Rehydrated, electrolytes normalised',     'Oral rehydration salts, Ondansetron 8mg PRN',                                                     'Increase oral fluid intake; avoid fasting',                    'GP in 1 week'),
(10, 10, 8,  '2021-07-15 14:00:00', 'Home',             'Stable, AF rate-controlled',              'Warfarin dose adjusted, Digoxin 125mcg OD, Metoprolol 50mg BD',                                   'INR check in 5 days; avoid NSAIDs; alcohol restriction',       'Cardiology in 4 weeks; GP in 1 week'),
(11, 11, 1,  '2022-04-25 15:00:00', 'Home',             'Stable CKD stage 3b, optimised',          'Amlodipine 10mg OD, Warfarin continued, Ferrous sulphate 200mg OD',                               'Restrict dietary protein; monthly renal bloods',               'Nephrology in 6 weeks; GP in 2 weeks'),
(12, 12, 7,  '2023-02-14 10:00:00', 'Home',             'Stable, conservative knee management',    'Acetaminophen 500mg QID PRN, Topical diclofenac gel BD',                                          'Physiotherapy referral; weight loss programme',                'Orthopaedics in 8 weeks'),
(13, 13, 8,  '2023-03-22 15:00:00', 'Rehabilitation',   'Stable post-STEMI, EF 44%',               'Aspirin 75mg OD, Ticagrelor 90mg BD, Bisoprolol 5mg OD, Ramipril 5mg OD, Rosuvastatin 40mg OD',  'Cardiac rehab programme; daily weight; fluid restriction',     'Cardiology in 6 weeks; cardiac rehab start'),
(14, 14, 2,  '2023-05-08 11:00:00', 'Home',             'Resolved septic shock, alert and stable', 'Co-Amoxiclav 625mg TDS x7d, Omeprazole 20mg OD',                                                 'Complete antibiotics; daily temperature monitoring',           'Infectious disease in 2 weeks; GP in 1 week'),
(15, 16, 8,  '2023-06-23 10:00:00', 'Home',             'Neurologically intact post-arrest',       'Aspirin 75mg OD, Metoprolol 25mg BD, Rosuvastatin 20mg OD',                                      'No driving for 6 months; avoid strenuous activity',            'Cardiology in 2 weeks; electrophysiology referral'),
(16, 17, 8,  '2022-12-12 14:00:00', 'Expired',          'Deceased — cardiogenic shock',            'N/A',                                                                                             'N/A',                                                          'N/A'),
(17, 18, 8,  '2023-07-20 15:00:00', 'Home',             'Stable post-PCI, EF 52%',                 'Aspirin 75mg OD, Clopidogrel 75mg OD, Ramipril 5mg OD, Bisoprolol 5mg OD, Atorvastatin 80mg OD', 'Cardiac rehab; no heavy lifting; low-fat diet',                'Cardiology in 4 weeks; GP in 1 week'),
(18, 19, 7,  '2023-08-09 12:00:00', 'Home',             'Resolved pneumonia, afebrile',            'Amoxicillin 500mg TDS x5d, Paracetamol 1g QID PRN',                                              'Complete antibiotic course; rest; increase fluids',            'GP in 1 week; repeat CXR in 6 weeks'),
(19, 20, 1,  '2023-09-19 11:00:00', 'Home',             'Stable, euvolaemic CHF',                  'Furosemide 80mg OD, Bisoprolol 5mg OD, Sacubitril/Valsartan 50mg BD, Eplerenone 25mg OD',        'Daily weight; fluid restriction 1.5L; salt restriction',       'Heart failure clinic in 2 weeks; GP in 1 week'),
(20, 21, 7,  '2022-10-08 14:00:00', 'Home',             'Resolved UTI, symptom-free',              'Trimethoprim 200mg BD x7d, Cranberry supplement',                                                 'Complete antibiotic course; increase fluid intake',            'GP in 1 week if symptoms recur'),
(21, 22, 1,  '2023-11-15 13:00:00', 'Home',             'Stable angina, optimised medically',      'Aspirin 75mg OD, Bisoprolol 5mg BD, Amlodipine 10mg OD, Isosorbide mononitrate 60mg OD',         'Angina action plan provided; avoid precipitants',              'Cardiology in 4 weeks; stress test in 6 weeks'),
(22, 23, 8,  '2022-05-15 16:00:00', 'Expired',          'Deceased — refractory cardiogenic shock', 'N/A',                                                                                             'N/A',                                                          'N/A');

-- ============================================================
-- END OF populate.sql
-- ============================================================
-- QUERY COVERAGE SUMMARY:
-- Q1  : TriageAssessments — priority IN ('High','Emergency'):
--        triage_id 2,3,4,5,7,8,10,13,14,15,16,17,18,20,22,23
-- Q2  : Patient 1 has 4 admissions (>3); Patients 6,20 have 0
-- Q3  : Admissions 9 (P5), 21 (P17) discharged with no SurgicalProcedure
-- Q4  : Admission 5 (P2) has RadiologyExam (exam_id=1) AND SurgicalProc (proc_id=1)
-- Q5  : stay_id 7  = ICU 11 days (Adm 7);  stay_id 16 = CCU 8 days (Adm 13)
-- Q6  : Patients 6 and 20 have 0 admissions
-- Q7  : Adm 8  (stay 9=ED → stay 10=ICU); Adm 13 (stay 15=ED → stay 16=CCU)
--        Adm 17 (stay 21=ED → stay 22=ICU)
-- Q8  : ICD9 '410.90' Primary in ICU/CCU admissions 13,17,18,23
-- Q9  : ICU/CCU stays: stay_id 7(11d), 16(8d), 22(10d), 24(8d), 30(6d)
-- Q10 : Adm 8 — surgery (proc_id=3) at 05:00, ICU entry (stay_id=10) at 08:00
-- Q11 : P7 (adm 10,11) has 3 radiology exams; P8 (adm 12) has 0 radiology exams
-- Q12 : note_id 2,10 contain "SEPSIS"; note_id 8,10 contain "READMISSION"
-- ============================================================
-- Q16 : Patient 14, admission 18 has ICU (stay 24) and CCU (stay 32)
