PRAGMA foreign_keys = ON;
-- 1. Patients (Parent)
CREATE TABLE Patients (
    patient_id INTEGER PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    date_of_birth DATE NOT NULL,
    date_of_death DATE, -- allow NULL because living patients
    gender VARCHAR(10) NOT NULL,
    address VARCHAR(100),
    phone_number VARCHAR(20),
    emergency_contact_name VARCHAR(100),
    emergency_contact_phone VARCHAR(20),
    life_status VARCHAR(20) NOT NULL CHECK (life_status IN ('Alive', 'Deceased'))
);
-- 2. Staff / Healthcare Professionals (Parent)
CREATE TABLE Staff (
    staff_id INTEGER PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL
);
-- 3. ICD-9 Dictionary (Parent Reference)
CREATE TABLE ICD9_Dictionary (
    icd9_code VARCHAR(10) PRIMARY KEY,
    short_description VARCHAR(100) NOT NULL,
    long_description TEXT,
    disease_category VARCHAR(100)
);
-- 4. Admissions (Child of Patients and Staff)
CREATE TABLE Admission (
    admission_id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL,
    admitting_professional_id INTEGER,
    admission_datetime TIMESTAMP NOT NULL,
    admission_type VARCHAR(20) NOT NULL CHECK (
        admission_type IN (
            'Emergency',
            'Urgent',
            'Elective',
            'Outpatient',
            'Newborn'
        )
    ),
    admission_source VARCHAR(50),
    reason_for_visit TEXT,
    current_condition TEXT, -- stores the patients condition for that admission
    insurance_info VARCHAR(50),
    admission_status VARCHAR(20) NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES Patients(patient_id),
    FOREIGN KEY (admitting_professional_id) REFERENCES Staff(staff_id) -- identifies the professional who admitted the patient
);
-- 5. Triage Assessments
CREATE TABLE TriageAssessments (
    triage_id INTEGER PRIMARY KEY,
    admission_id INTEGER NOT NULL,
    nurse_id INTEGER NOT NULL,
    assessment_datetime TIMESTAMP NOT NULL,
    blood_pressure VARCHAR(20),
    heart_rate INTEGER,
    respiratory_rate INTEGER,
    body_temperature DECIMAL(4, 1),
    oxygen_saturation INTEGER,
    pain_level INTEGER CHECK (
        pain_level BETWEEN 0 AND 10
    ),
    reported_symptoms TEXT,
    known_allergies TEXT,
    current_medications TEXT,
    triage_priority_level VARCHAR(20) NOT NULL,
    -- e.g. 'High', 'Emergency', etc.
    FOREIGN KEY (admission_id) REFERENCES Admission(admission_id),
    FOREIGN KEY (nurse_id) REFERENCES Staff(staff_id)
);
-- 6. Unit Stays / Ward Transfers
CREATE TABLE UnitStays (
    stay_id INTEGER PRIMARY KEY,
    admission_id INTEGER NOT NULL,
    attending_staff_id INTEGER NOT NULL,
    unit_type VARCHAR(20) NOT NULL CHECK (
        unit_type IN ('ED', 'CCU', 'ICU', 'General Ward', 'MICU', 'SICU')
    ),
    ward_name VARCHAR(50),
    room_number VARCHAR(20),
    bed_number VARCHAR(20),
    entry_datetime TIMESTAMP NOT NULL,
    exit_datetime TIMESTAMP,
    transfer_reason VARCHAR(100),
    FOREIGN KEY (admission_id) REFERENCES Admission(admission_id),
    FOREIGN KEY (attending_staff_id) REFERENCES Staff(staff_id)
);

-- 7. Diagnostic Examination
CREATE TABLE DiagnosticExamination (
	examination_id INTEGER PRIMARY KEY,
	examination_type VARCHAR(50) NOT NULL CHECK (examination_type IN ('RadiologyExamination')),
	order_id INTEGER NOT NULL,
	FOREIGN KEY (order_id) REFERENCES DiagnosticOrder(order_id)
);

-- 8. Diagnostic Orders
CREATE TABLE DiagnosticOrder (
    order_id INTEGER PRIMARY KEY,
    admission_id INTEGER NOT NULL,
    ordering_doctor_id INTEGER NOT NULL,
    requested_date_time TIMESTAMP NOT NULL,
    reason_for_examination TEXT,
    priority VARCHAR(20),
    order_status VARCHAR(20),
    FOREIGN KEY (admission_id) REFERENCES Admission(admission_id),
    FOREIGN KEY (ordering_doctor_id) REFERENCES Staff(staff_id)
);

-- 9. Radiology Examinations
CREATE TABLE RadiologyExamination (
    exam_id INTEGER PRIMARY KEY NOT NULL,
    technician_id INTEGER NOT NULL,
    examined_datetime TIMESTAMP NOT NULL,
    examination_type VARCHAR(50) NOT NULL,
    body_area VARCHAR(50),
    exam_status VARCHAR(20),
    image_url TEXT,
    report TEXT,
    FOREIGN KEY (exam_id) REFERENCES DiagnosticExamination(examination_id),
    FOREIGN KEY (technician_id) REFERENCES Staff(staff_id)
);
-- 10. Surgical Procedures
CREATE TABLE SurgicalProcedures (
    procedure_id INTEGER PRIMARY KEY,
    admission_id INTEGER NOT NULL,
    procedure_name VARCHAR(100) NOT NULL,
    procedure_date_time TIMESTAMP NOT NULL,
    FOREIGN KEY (admission_id) REFERENCES Admission(admission_id)
);
-- 11. Diagnoses
CREATE TABLE Diagnosis (
    diagnosis_id INTEGER PRIMARY KEY,
    admission_id INTEGER NOT NULL,
    icd9_code VARCHAR(10) NOT NULL,
    diagnosing_doctor_id INTEGER NOT NULL,
    diagnosis_datetime TIMESTAMP NOT NULL,
    diagnosis_type VARCHAR(20) NOT NULL CHECK (diagnosis_type IN ('Primary', 'Secondary')),
    FOREIGN KEY (admission_id) REFERENCES Admission(admission_id),
    FOREIGN KEY (icd9_code) REFERENCES ICD9_Dictionary(icd9_code),
    FOREIGN KEY (diagnosing_doctor_id) REFERENCES Staff(staff_id)
);
-- 12. Clinical Notes
CREATE TABLE ClinicalNote (
    note_id INTEGER PRIMARY KEY,
    admission_id INTEGER NOT NULL,
    author_staff_id INTEGER NOT NULL,
    note_type VARCHAR(50) NOT NULL,
    -- e.g. 'Emergency Assessment', 'Progress Note', 'Discharge Summary'
    creation_datetime TIMESTAMP NOT NULL,
    note_content TEXT,
    symptoms TEXT, -- what the patient reports feeling
    physical_examination TEXT, -- what the professional observes during examination
    initial_findings TEXT, -- initial observations/results to an assesment 
    suspected_condition TEXT, -- the condition initialy suspected before confirming diagnosis
    initial_treatment_plan TEXT, -- the treatment initially planned
    planned_examinations TEXT,
    FOREIGN KEY (admission_id) REFERENCES Admission(admission_id),
    FOREIGN KEY (author_staff_id) REFERENCES Staff(staff_id)
);
-- 13. Discharge Records (1:1 with Admissions)
CREATE TABLE DischargeRecords (
    discharge_id INTEGER PRIMARY KEY,
    admission_id INTEGER NOT NULL UNIQUE,
    discharging_physician_id INTEGER NOT NULL,
    discharge_datetime TIMESTAMP NOT NULL,
    discharge_destination VARCHAR(50) NOT NULL,
    -- e.g. 'Home', 'Expired', 'Rehabilitation'
    condition_at_discharge TEXT,
    prescribed_medications TEXT,
    followup_instructions TEXT,
    followup_appointments TEXT,
    FOREIGN KEY (admission_id) REFERENCES Admission(admission_id),
    FOREIGN KEY (discharging_physician_id) REFERENCES Staff(staff_id)
);
-- 14. Source Systems
CREATE TABLE SourceSystem (
    source_system_id INTEGER PRIMARY KEY,
    source_code CHAR(1) NOT NULL UNIQUE CHECK (source_code IN ('A', 'B', 'C', 'D')),
    continent VARCHAR(30) NOT NULL UNIQUE,
    file_format VARCHAR(10) NOT NULL CHECK (
        file_format IN ('TXT', 'CSV', 'XML', 'JSON')
    )
);

-- 15. Source Identifier Mapping
CREATE TABLE IdentifierMap (
    entity_type VARCHAR(30) NOT NULL,
    source_system_id INTEGER NOT NULL,
    source_local_id VARCHAR(50) NOT NULL,
    integrated_id VARCHAR(50) NOT NULL,
    match_method VARCHAR(30) NOT NULL DEFAULT 'new',
    PRIMARY KEY (
        entity_type,
        source_system_id,
        source_local_id
    ),
    FOREIGN KEY (source_system_id)
        REFERENCES SourceSystem(source_system_id)
);