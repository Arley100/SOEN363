-- Phase 1 queries on hospital_integrated.db
-- Select a complete query to run it individually

-- --------------------------------------------------------------------
-- Q1: High-priority emergency patients
-- Join patients, admissions and triage to find high-priority emergency visits
SELECT p.first_name, p.last_name, a.admission_datetime
FROM Patients p
INNER JOIN Admission a ON p.patient_id = a.patient_id
INNER JOIN TriageAssessments ta ON ta.admission_id = a.admission_id
WHERE LOWER(triage_priority_level) = 'high' AND a.admission_type = 'Emergency';

-- --------------------------------------------------------------------
-- Q2: Patients with more than three admissions
-- Group admissions by patient and keep counts greater than three
SELECT p.patient_id, p.first_name, p.last_name, COUNT (*) AS admissions_count
FROM Patients p
INNER JOIN Admission a ON p.patient_id = a.patient_id
GROUP BY p.patient_id, p.first_name, p.last_name
HAVING COUNT(*) > 3;

-- --------------------------------------------------------------------
-- Q3: Discharged without a surgical procedure
-- Keep discharged admissions with no recorded surgical procedure
SELECT p.first_name, p.last_name, admission_datetime, discharge_datetime
FROM Patients p
INNER JOIN Admission a ON p.patient_id = a.patient_id
INNER JOIN DischargeRecords dr ON dr.admission_id = a.admission_id
WHERE NOT EXISTS ( SELECT 1
FROM SurgicalProcedures sp
WHERE sp.admission_id = a.admission_id );

-- --------------------------------------------------------------------
-- Q4: Radiology and surgery in the same admission
-- Follow the examination links and keep patients with surgery in the same admission
SELECT DISTINCT p.first_name, p.last_name, p.patient_id
FROM Patients p
INNER JOIN Admission a ON p.patient_id = a.patient_id
INNER JOIN SurgicalProcedures sp ON sp.admission_id = a.admission_id
INNER JOIN DiagnosticOrder dord ON dord.admission_id = a.admission_id
INNER JOIN DiagnosticExamination de ON de.order_id = dord.order_id
WHERE de.examination_type = 'RadiologyExamination';

-- --------------------------------------------------------------------
-- Q5: ICU or CCU stays longer than seven days
-- Calculate completed ICU and CCU stay lengths and keep those over seven days
SELECT first_name, last_name, unit_type, entry_datetime, exit_datetime,
  ROUND((JULIANDAY(exit_datetime) - JULIANDAY(entry_datetime)) * 86400) AS length_seconds
FROM UnitStays
INNER JOIN Admission ON Admission.admission_id = UnitStays.admission_id
INNER JOIN Patients ON Patients.patient_id = Admission.patient_id
WHERE JULIANDAY(exit_datetime) - JULIANDAY(entry_datetime) > 7 AND unit_type IN ('ICU', 'CCU');

-- --------------------------------------------------------------------
-- Q6: Number of admissions per patient
-- Keep every patient and count admissions while ignoring missing matches
SELECT COUNT(Admission.patient_id) AS admission_count, Patients.patient_id, first_name,
  last_name
FROM Patients
LEFT JOIN Admission ON Admission.patient_id = Patients.patient_id
GROUP BY Patients.patient_id, first_name, last_name
ORDER BY admission_count DESC;

-- --------------------------------------------------------------------
-- Q7: From the Emergency Department to ICU or CCU
-- Find an ED stay followed by an ICU or CCU stay in the same admission
SELECT DISTINCT p.patient_id, p.first_name, p.last_name
FROM Patients p
INNER JOIN Admission a ON a.patient_id = p.patient_id
WHERE EXISTS ( SELECT 1
FROM UnitStays ed
WHERE ed.admission_id = a.admission_id AND ed.unit_type = 'ED' AND EXISTS ( SELECT 1
FROM UnitStays critical
WHERE critical.admission_id = a.admission_id AND critical.unit_type IN ('ICU', 'CCU') AND
  critical.entry_datetime > ed.entry_datetime ) );

-- --------------------------------------------------------------------
-- Q8: Most frequent primary diagnosis with an ICU or CCU stay
-- Count primary diagnosis assignments for admissions with an ICU or CCU stay
SELECT count(d.icd9_code) AS times_assigned, d.icd9_code, i.short_description,
  i.long_description
FROM Diagnosis d
INNER JOIN ICD9_Dictionary i ON d.icd9_code = i.icd9_code
WHERE EXISTS ( SELECT 1
FROM UnitStays u
WHERE u.unit_type IN ('ICU', 'CCU') AND d.admission_id = u.admission_id ) AND
  d.diagnosis_type = 'Primary'
GROUP BY d.icd9_code
ORDER BY times_assigned DESC
LIMIT 1;

-- --------------------------------------------------------------------
-- Q9: Average length of stay per critical care unit type
-- Average completed stay lengths separately for each critical care unit type
SELECT u.unit_type, COUNT(*) AS completed_stays, ROUND(AVG(julianday(u.exit_datetime) -
  julianday(u.entry_datetime)), 2) AS average_length_of_stay_days
FROM UnitStays u
WHERE u.unit_type IN ('ICU', 'CCU', 'MICU', 'SICU') AND u.exit_datetime IS NOT NULL
GROUP BY u.unit_type
ORDER BY u.unit_type;

-- --------------------------------------------------------------------
-- Q10: Surgery before entering ICU or CCU
-- Compare surgery and ICU or CCU entry times within the same admission
SELECT p.first_name || ' ' || p.last_name AS patient_name, s.procedure_name,
  s.procedure_date_time, u.unit_type AS critical_care_unit_type, u.entry_datetime AS
  unit_entry_time
FROM SurgicalProcedures s
JOIN UnitStays u ON u.admission_id = s.admission_id AND u.unit_type IN ('ICU', 'CCU') AND s.procedure_date_time < u.entry_datetime
JOIN Admission a ON a.admission_id = s.admission_id
JOIN Patients p ON p.patient_id = a.patient_id
ORDER BY s.procedure_date_time;

-- --------------------------------------------------------------------
-- Q11: Radiology examinations per patient
-- Keep every patient and count linked radiology examinations
SELECT p.patient_id, p.first_name || ' ' || p.last_name AS patient_name, COUNT(r.exam_id) AS
  radiology_examinations
FROM Patients p
LEFT JOIN Admission a ON a.patient_id = p.patient_id
LEFT JOIN DiagnosticOrder o ON o.admission_id = a.admission_id
LEFT JOIN DiagnosticExamination e ON e.order_id = o.order_id
LEFT JOIN RadiologyExamination r ON r.exam_id = e.examination_id
GROUP BY p.patient_id, p.first_name, p.last_name
ORDER BY radiology_examinations DESC, p.patient_id;

-- --------------------------------------------------------------------
-- Q12: Discharge summaries containing recovery
-- Search discharge-summary text without distinguishing upper and lower case
SELECT DISTINCT p.patient_id, p.first_name || ' ' || p.last_name AS patient_name
FROM ClinicalNote c
JOIN Admission a ON a.admission_id = c.admission_id
JOIN Patients p ON p.patient_id = a.patient_id
WHERE c.note_type = 'Discharge Summary' AND LOWER(c.note_content) LIKE '%recovery%'
ORDER BY p.patient_id;

-- --------------------------------------------------------------------
-- Q13: Radiology without an ICU or CCU stay
-- Keep admissions with radiology examinations and no ICU or CCU stay
SELECT DISTINCT Admission.admission_id, Patients.first_name, Patients.last_name,
  Admission.admission_datetime
FROM Admission
INNER JOIN Patients ON Admission.patient_id = Patients.patient_id
INNER JOIN DiagnosticOrder ON Admission.admission_id = DiagnosticOrder.admission_id
INNER JOIN DiagnosticExamination ON DiagnosticOrder.order_id = DiagnosticExamination.order_id
INNER JOIN RadiologyExamination ON DiagnosticExamination.examination_id =
  RadiologyExamination.exam_id
WHERE Admission.admission_id NOT IN ( SELECT UnitStays.admission_id
FROM UnitStays
WHERE UnitStays.unit_type IN ('ICU', 'CCU') )
ORDER BY Admission.admission_id;

-- --------------------------------------------------------------------
-- Q14: Longest completed hospital stay
-- Find the longest completed admission and include all ties
SELECT Patients.patient_id, Patients.first_name, Patients.last_name, Admission.admission_id,
  Admission.admission_datetime, DischargeRecords.discharge_datetime,
  ROUND(JULIANDAY(DischargeRecords.discharge_datetime) -
  JULIANDAY(Admission.admission_datetime), 2) AS stay_days
FROM Admission
INNER JOIN Patients ON Admission.patient_id = Patients.patient_id
INNER JOIN DischargeRecords ON Admission.admission_id = DischargeRecords.admission_id
WHERE Admission.admission_status = 'Completed' AND
  JULIANDAY(DischargeRecords.discharge_datetime) - JULIANDAY(Admission.admission_datetime) =
  ( SELECT MAX(JULIANDAY(DischargeRecords.discharge_datetime) -
  JULIANDAY(Admission.admission_datetime))
FROM Admission
INNER JOIN DischargeRecords ON Admission.admission_id = DischargeRecords.admission_id
WHERE Admission.admission_status = 'Completed' )
ORDER BY Patients.patient_id, Admission.admission_id;

-- --------------------------------------------------------------------
-- Q15: Unit transfers per patient
-- Subtract the first unit placement in each admission from the total stays
SELECT Patients.patient_id, Patients.first_name, Patients.last_name, COUNT(UnitStays.stay_id)
  - COUNT(DISTINCT UnitStays.admission_id) AS transfer_count
FROM Patients
LEFT JOIN Admission ON Patients.patient_id = Admission.patient_id
LEFT JOIN UnitStays ON Admission.admission_id = UnitStays.admission_id
GROUP BY Patients.patient_id, Patients.first_name, Patients.last_name
ORDER BY Patients.patient_id;

-- --------------------------------------------------------------------
-- Q16: More than one critical care unit type in one admission
-- Count distinct critical care types within each admission and keep counts over one
SELECT DISTINCT Patients.patient_id, Patients.first_name, Patients.last_name
FROM Patients
INNER JOIN Admission ON Patients.patient_id = Admission.patient_id
INNER JOIN UnitStays ON Admission.admission_id = UnitStays.admission_id
WHERE UnitStays.unit_type IN ('MICU', 'SICU', 'ICU', 'CCU')
GROUP BY Patients.patient_id, Patients.first_name, Patients.last_name, Admission.admission_id
HAVING COUNT(DISTINCT UnitStays.unit_type) > 1
ORDER BY Patients.patient_id;

-- --------------------------------------------------------------------
-- Q17: Admissions with more than one distinct ICD-9 code
-- Count distinct ICD-9 codes within each admission
SELECT (p.first_name || ' ' || p.last_name) AS patient_name, a.admission_id, COUNT(DISTINCT
  d.icd9_code) AS distinct_icd9_count
FROM Patients p
JOIN Admission a ON p.patient_id = a.patient_id
JOIN Diagnosis d ON a.admission_id = d.admission_id
GROUP BY a.admission_id, p.patient_id, p.first_name, p.last_name
HAVING COUNT(DISTINCT d.icd9_code) > 1;

-- --------------------------------------------------------------------
-- Q18: Latest clinical note per patient
-- Keep notes matching the latest note time for each patient, including ties
SELECT (p.first_name || ' ' || p.last_name) AS patient_name, cn.note_type,
  cn.creation_datetime, cn.note_content
FROM ClinicalNote cn
JOIN Admission a ON cn.admission_id = a.admission_id
JOIN Patients p ON a.patient_id = p.patient_id
WHERE cn.creation_datetime = ( SELECT MAX(cn2.creation_datetime)
FROM ClinicalNote cn2
JOIN Admission a2 ON cn2.admission_id = a2.admission_id
WHERE a2.patient_id = p.patient_id );

-- --------------------------------------------------------------------
-- Q19: Patients who died during the hospital stay
-- Read the recorded patient death date for admissions whose discharge indicates death
SELECT (p.first_name || ' ' || p.last_name) AS patient_name, a.admission_datetime AS
  admission_date, p.date_of_death AS date_of_death, d.icd9_code AS primary_icd9_diagnosis
FROM DischargeRecords dr
JOIN Admission a ON dr.admission_id = a.admission_id
JOIN Patients p ON a.patient_id = p.patient_id
LEFT JOIN Diagnosis d ON d.admission_id = a.admission_id AND d.diagnosis_type = 'Primary'
WHERE dr.discharge_destination IN ('Expired', 'Deceased') OR dr.condition_at_discharge LIKE '%Deceased%';

-- --------------------------------------------------------------------
-- Q20: Surgery and radiology on the same day
-- Compare surgery and radiology dates in UTC within the same admission
SELECT (p.first_name || ' ' || p.last_name) AS patient_name, a.admission_id,
  sp.procedure_name AS procedure_type, re.examination_type AS radiology_examination_type,
  DATE(sp.procedure_date_time) AS common_date
FROM Patients p
JOIN Admission a ON p.patient_id = a.patient_id
JOIN SurgicalProcedures sp ON a.admission_id = sp.admission_id
JOIN DiagnosticOrder ord ON a.admission_id = ord.admission_id
JOIN DiagnosticExamination de ON de.order_id = ord.order_id
JOIN RadiologyExamination re ON de.examination_id = re.exam_id
WHERE DATE(sp.procedure_date_time) = DATE(re.examined_datetime)
ORDER BY a.admission_id;
