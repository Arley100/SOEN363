from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Any
from zoneinfo import ZoneInfo

from pydantic import (
    AfterValidator,
    BaseModel,
    Field,
    ValidationError,
    ValidationInfo,
    ValidatorFunctionWrapHandler,
    WrapValidator,
)
from pydantic_core import PydanticUseDefault


def ensure_timezone(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=ZoneInfo("Brazil/West"))
    return dt


DateTimeWithDefaultTZ = Annotated[datetime, AfterValidator(ensure_timezone)]


def Default() -> WrapValidator:
    """Validator that uses the default value if validation fails."""

    def use_fallback(
        value: Any,
        handler: ValidatorFunctionWrapHandler,
        _info: ValidationInfo,
    ) -> Any:
        try:
            return handler(value)
        except ValidationError as error:
            raise PydanticUseDefault from error

    return WrapValidator(use_fallback)


class CaseInsensitiveEnum(StrEnum):
    @classmethod
    def __missing__(cls, value: object):
        if isinstance(value, str):
            lowercase = value.lower()
            for member in cls:
                if member.lower() == lowercase:
                    return member

        return None


class Gender(CaseInsensitiveEnum):
    Male = "Male"
    Female = "Female"
    Undefined = "Undefined"


class LifeStatus(CaseInsensitiveEnum):
    Alive = "Alive"
    Deceased = "Deceased"


class AdmissionType(CaseInsensitiveEnum):
    Emergency = "Emergency"
    Urgent = "Urgent"
    Elective = "Elective"
    Outpatient = "Outpatient"
    Newborn = "Newborn"


class TriagePriority(CaseInsensitiveEnum):
    Low = "Low"
    Medium = "Medium"
    High = "High"
    Emergency = "Emergency"


class UnitType(CaseInsensitiveEnum):
    ED = "ED"
    CCU = "CCU"
    ICU = "ICU"
    GeneralWard = "General Ward"


class DiagnosisType(CaseInsensitiveEnum):
    Primary = "Primary"
    Secondary = "Secondary"


class DiagnosticOrderPriority(CaseInsensitiveEnum):
    Routine = "Routine"
    Urgent = "Urgent"
    Emergency = "Emergency"


class DiagnosticOrderStatus(CaseInsensitiveEnum):
    Completed = "Completed"


class ExaminationType(CaseInsensitiveEnum):
    RadiologyExamination = "RadiologyExamination"


class RadiologyExaminationType(CaseInsensitiveEnum):
    Chest = "Chest X-ray"
    CT = "CT Scan"
    Ultrasound = "Ultrasound"


class BodyArea(CaseInsensitiveEnum):
    Chest = "Chest"
    Abdomen = "Abdomen"
    Pelvis = "Pelvis"
    Head = "Head"
    LowerExtermity = "Lower Extremity"


class ExaminationStatus(CaseInsensitiveEnum):
    Completed = "Completed"


class DischargeDestination(CaseInsensitiveEnum):
    Home = "Home"
    Rehabilitation = "Rehabilitation"
    Expired = "Expired"


class Patient(BaseModel):
    patient_id: int
    first_name: str
    last_name: str
    date_of_birth: date
    date_of_death: date | None
    gender: Gender = Gender.Undefined
    address: str | None
    phone_number: str | None
    emergency_contact_name: str | None
    emergency_contact_phone: str | None
    life_status: LifeStatus


class Staff(BaseModel):
    staff_id: int
    first_name: str
    last_name: str


class ICD9Dictionary(BaseModel):
    icd9_code: str = Field(pattern=r"^\d\d\d(\.\d{0,3})?$")
    short_description: str
    long_description: str | None
    disease_category: str | None


class Admission(BaseModel):
    admission_id: int
    patient_id: int
    admitting_professional_id: int
    admission_datetime: DateTimeWithDefaultTZ
    admission_type: AdmissionType = AdmissionType.Elective
    admission_source: str | None
    reason_for_visit: str | None
    current_condition: str | None
    insurance_info: str | None
    admission_status: str


class TriageAssessment(BaseModel):
    triage_id: int
    admission_id: int
    nurse_id: int
    assessment_datetime: DateTimeWithDefaultTZ
    blood_pressure: str | None
    heart_rate: int | None
    respiratory_rate: int | None
    body_temperature: float | None
    oxygen_saturation: int | None
    pain_level: Annotated[int | None, Field(default=None, ge=0, le=10), Default()] = (
        None
    )
    reported_symptoms: str | None
    known_allergies: str | None
    current_medications: str | None
    triage_priority_level: TriagePriority


class UnitStay(BaseModel):
    stay_id: int
    admission_id: int
    attending_staff_id: int
    unit_type: UnitType
    ward_name: str | None
    room_number: str | None
    bed_number: str | None
    entry_datetime: DateTimeWithDefaultTZ
    exit_datetime: DateTimeWithDefaultTZ | None
    transfer_reason: str | None


class Diagnosis(BaseModel):
    diagnosis_id: int
    admission_id: int
    icd9_code: str
    diagnosing_doctor_id: int
    diagnosis_datetime: DateTimeWithDefaultTZ
    diagnosis_type: DiagnosisType


class DiagnosticExamination(BaseModel):
    examination_id: int
    examination_type: ExaminationType
    order_id: int


class RadiologyExamination(BaseModel):
    exam_id: int
    technician_id: int
    examined_datetime: DateTimeWithDefaultTZ
    examination_type: RadiologyExaminationType
    body_area: BodyArea | None
    exam_status: ExaminationStatus | None
    image_url: str | None
    report: str | None


class DiagnosticOrder(BaseModel):
    order_id: int
    admission_id: int
    ordering_doctor_id: int
    requested_date_time: DateTimeWithDefaultTZ
    reason_for_examination: str | None
    priority: DiagnosticOrderPriority | None
    order_status: DiagnosticOrderStatus | None


class SurgicalProcedure(BaseModel):
    procedure_id: int
    admission_id: int
    procedure_name: str
    procedure_date_time: DateTimeWithDefaultTZ


class ClinicalNote(BaseModel):
    note_id: int
    admission_id: int
    author_staff_id: int
    note_type: str
    creation_datetime: DateTimeWithDefaultTZ
    note_content: str | None
    symptoms: str | None
    physical_examination: str | None
    initial_findings: str | None
    suspected_condition: str | None
    initial_treatment_plan: str | None
    planned_examinations: str | None


class Discharge(BaseModel):
    discharge_id: int
    admission_id: int
    discharging_physician_id: int
    discharge_datetime: DateTimeWithDefaultTZ
    discharge_destination: DischargeDestination
    condition_at_discharge: str | None
    prescribed_medications: str | None
    followup_instructions: str | None
    followup_appointments: str | None


class ContinentDRecords(BaseModel):
    patients: list[Patient]
    staff: list[Staff]
    icd9_dictionary: list[ICD9Dictionary]
    admissions: list[Admission]
    triage_assessments: list[TriageAssessment]
    unit_stays: list[UnitStay]
    diagnostic_examinations: list[DiagnosticExamination]
    diagnostic_orders: list[DiagnosticOrder]
    radiology_examinations: list[RadiologyExamination]
    surgical_procedures: list[SurgicalProcedure]
    diagnoses: list[Diagnosis]
    clinical_notes: list[ClinicalNote]
    discharge_records: list[Discharge]
