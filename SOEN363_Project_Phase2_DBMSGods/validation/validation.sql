-- 1. Completed admissions without a primary diagnosis
SELECT a.admission_id
FROM Admission a
WHERE a.admission_status = 'Completed'
  AND NOT EXISTS (
      SELECT 1
      FROM Diagnosis d
      WHERE d.admission_id = a.admission_id
        AND d.diagnosis_type = 'Primary'
  );

-- 2. Completed admissions without a discharge record
SELECT a.admission_id
FROM Admission a
WHERE a.admission_status = 'Completed'
  AND NOT EXISTS (
      SELECT 1
      FROM DischargeRecords dr
      WHERE dr.admission_id = a.admission_id
  );

-- 3. Discharges that do not occur after admission
SELECT a.admission_id,
       a.admission_datetime,
       dr.discharge_datetime
FROM Admission a
INNER JOIN DischargeRecords dr
    ON dr.admission_id = a.admission_id
WHERE dr.discharge_datetime <= a.admission_datetime;

-- 4. Unit stays where exit does not occur after entry
SELECT stay_id,
       admission_id,
       entry_datetime,
       exit_datetime
FROM UnitStays
WHERE exit_datetime <= entry_datetime;

-- 5. Unit stays outside the admission period
SELECT us.stay_id,
       us.admission_id,
       a.admission_datetime,
       us.entry_datetime,
       us.exit_datetime,
       dr.discharge_datetime
FROM UnitStays us
INNER JOIN Admission a
    ON a.admission_id = us.admission_id
LEFT JOIN DischargeRecords dr
    ON dr.admission_id = a.admission_id
WHERE us.entry_datetime < a.admission_datetime
   OR us.entry_datetime > dr.discharge_datetime
   OR us.exit_datetime > dr.discharge_datetime;

-- 6. Surgical procedures outside the admission period
SELECT sp.procedure_id,
       sp.admission_id,
       a.admission_datetime,
       sp.procedure_date_time,
       dr.discharge_datetime
FROM SurgicalProcedures sp
INNER JOIN Admission a
    ON a.admission_id = sp.admission_id
LEFT JOIN DischargeRecords dr
    ON dr.admission_id = sp.admission_id
WHERE sp.procedure_date_time < a.admission_datetime
   OR sp.procedure_date_time > dr.discharge_datetime;

-- 7. Radiology examinations outside the admission period
SELECT re.exam_id,
       a.admission_id,
       a.admission_datetime,
       re.examined_datetime,
       dr.discharge_datetime
FROM RadiologyExamination re
INNER JOIN DiagnosticExamination de
    ON de.examination_id = re.exam_id
INNER JOIN DiagnosticOrder diagnostic_order
    ON diagnostic_order.order_id = de.order_id
INNER JOIN Admission a
    ON a.admission_id = diagnostic_order.admission_id
LEFT JOIN DischargeRecords dr
    ON dr.admission_id = a.admission_id
WHERE re.examined_datetime < a.admission_datetime
   OR re.examined_datetime > dr.discharge_datetime;

-- 8. Source A admission statuses that disagree with the discharge records
SELECT a.admission_id, a.admission_status, dr.discharge_id
FROM Admission a
INNER JOIN IdentifierMap m
    ON m.entity_type = 'Admission' AND m.integrated_id = CAST(a.admission_id AS TEXT)
INNER JOIN SourceSystem s ON s.source_system_id = m.source_system_id
LEFT JOIN DischargeRecords dr ON dr.admission_id = a.admission_id
WHERE s.source_code = 'A'
  AND (a.admission_status NOT IN ('Completed', 'Active')
       OR (a.admission_status = 'Active' AND dr.discharge_id IS NOT NULL));

-- 9. Dictionary entries without a usable ICD-9 code
SELECT icd9_code, short_description
FROM ICD9_Dictionary
WHERE icd9_code IS NULL OR TRIM(icd9_code) = '';

-- 10. General radiology examinations without their radiology details
SELECT de.examination_id, de.order_id
FROM DiagnosticExamination de
LEFT JOIN RadiologyExamination re ON re.exam_id = de.examination_id
WHERE de.examination_type = 'RadiologyExamination'
  AND re.exam_id IS NULL;
