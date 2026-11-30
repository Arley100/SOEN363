-- 1. Integrated patient and admission counts by source and continent
-- Count mappings separately because several source IDs may refer to one patient
SELECT s.source_code, s.continent,
       SUM(CASE WHEN m.entity_type = 'Patient' THEN 1 ELSE 0 END) AS patient_source_ids,
       COUNT(DISTINCT CASE WHEN m.entity_type = 'Patient' THEN m.integrated_id END) AS integrated_patients,
       SUM(CASE WHEN m.entity_type = 'Admission' THEN 1 ELSE 0 END) AS admission_source_ids,
       COUNT(DISTINCT CASE WHEN m.entity_type = 'Admission' THEN m.integrated_id END) AS integrated_admissions
FROM SourceSystem s
LEFT JOIN IdentifierMap m ON m.source_system_id = s.source_system_id
GROUP BY s.source_system_id, s.source_code, s.continent
ORDER BY s.source_code;

-- 2. Admission counts by standardized admission type across continents
SELECT s.continent, a.admission_type, COUNT(DISTINCT a.admission_id) AS admissions
FROM SourceSystem s
JOIN IdentifierMap m ON m.source_system_id = s.source_system_id AND m.entity_type = 'Admission'
JOIN Admission a ON a.admission_id = m.integrated_id
GROUP BY s.continent, a.admission_type
ORDER BY s.continent, admissions DESC;

-- 3. Most frequently assigned primary ICD-9 diagnoses by continent
-- Keep all tied codes for the highest count within each continent
WITH primary_counts AS (
    SELECT s.continent, d.icd9_code, COUNT(DISTINCT d.diagnosis_id) AS primary_diagnoses
    FROM SourceSystem s
    JOIN IdentifierMap m ON m.source_system_id = s.source_system_id AND m.entity_type = 'Diagnosis'
    JOIN Diagnosis d ON d.diagnosis_id = m.integrated_id
    WHERE d.diagnosis_type = 'Primary'
    GROUP BY s.continent, d.icd9_code
)
SELECT p.continent, p.icd9_code, i.short_description, p.primary_diagnoses
FROM primary_counts p
JOIN ICD9_Dictionary i ON i.icd9_code = p.icd9_code
WHERE p.primary_diagnoses = (
    SELECT MAX(other.primary_diagnoses)
    FROM primary_counts other WHERE other.continent = p.continent
)
ORDER BY p.continent, p.icd9_code;

-- 4. Average completed admission duration by continent in days
SELECT s.continent, COUNT(*) AS completed_admissions,
       ROUND(AVG(julianday(dr.discharge_datetime) - julianday(a.admission_datetime)), 2) AS average_days
FROM SourceSystem s
JOIN IdentifierMap m ON m.source_system_id = s.source_system_id AND m.entity_type = 'Admission'
JOIN Admission a ON a.admission_id = m.integrated_id
JOIN DischargeRecords dr ON dr.admission_id = a.admission_id
WHERE a.admission_status = 'Completed'
GROUP BY s.continent
ORDER BY s.continent;

-- 5. Evidence that the same original patient ID has separate integrated IDs
SELECT m.source_local_id, s.source_code, s.continent, m.integrated_id,
       p.first_name, p.last_name
FROM IdentifierMap m
JOIN SourceSystem s ON s.source_system_id = m.source_system_id
JOIN Patients p ON p.patient_id = m.integrated_id
WHERE m.entity_type = 'Patient' AND m.source_local_id = '1'
ORDER BY s.source_code;

-- 6. Orphan checks across all declared foreign keys
-- An empty result means there are no foreign key violations
PRAGMA foreign_key_check;

-- Chronology checks and their outputs are also provided in validation/validation.sql
-- See validation_results/source_D/check_3.csv through check_7.csv for the four-source run
