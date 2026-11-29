#!/usr/bin/env python
"""
generate_xml_source.py - Source C (Africa / South Africa), XML format.

Builds the synthetic raw data for the XML source of the SOEN 363 Phase 2 project.

Outputs (in raw/):
  hospital_records.xml   patients -> admissions -> triage, unit stays, diagnoses,
                         diagnostic requests (-> imaging), procedures, discharge
  clinical_notes.xml     clinical notes, flat; each note points at an admission by ID
  staff.xml              hospital staff
  planted_defects.csv    every data-quality problem that was planted on purpose

How it works:
  1. Build a clean, internally consistent hospital "world"
     (valid timelines, valid references, real ICD-9 codes).
  2. Inject a controlled set of data-quality defects. Every defect is
     written to planted_defects.csv.
  3. Write the XML files.

All random choices use a fixed seed, so every run produces identical files.
ICD-9 diagnosis codes and procedure names come from the official CMS ICD-9-CM v32
files in ../reference/icd9_cms_v32/, and every code used is checked against them.

Run:  python generate_xml_source.py        (Python 3.9+, standard library only)
"""

import csv
import random
import sys
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from pathlib import Path

# =============================================================================
# CONFIG
# =============================================================================
SEED = 363
HERE = Path(__file__).resolve().parent
RAW_DIR = HERE / "raw"
CMS_DIR = HERE.parent / "reference" / "icd9_cms_v32"

SOURCE_SYSTEM = "GautengProvincialHIS"          # fictional
FACILITY = "Gauteng Provincial Hospital (fictional)"
EXPORT_DT = datetime(2025, 1, 31, 23, 59)        # data extract time, local SAST
WINDOW_START = datetime(2021, 1, 4)
LAST_ADMIT = datetime(2025, 1, 15)

N_PATIENTS = 520
N_NEWBORNS = 14
ORDER_RATE = 0.62          # scales how many admissions get an imaging request

DATE_FMT = "%Y/%m/%d"              # South African standard: YYYY/MM/DD
DT_FMT = "%Y/%m/%d %H:%M"          # 24-hour, local time (SAST, UTC+2)

rng = random.Random(SEED)

# =============================================================================
# OFFICIAL ICD-9-CM (CMS v32)
# =============================================================================


def load_cms(filename):
    """CMS files are 'CODE<spaces>Description', codes stored without dots."""
    out = {}
    with open(CMS_DIR / filename, encoding="latin-1") as f:
        for line in f:
            code, _, desc = line.rstrip("\n").partition(" ")
            if code:
                out[code] = desc.strip()
    return out


CMS_DX = load_cms("CMS32_DESC_LONG_DX.txt")
CMS_SG = load_cms("CMS32_DESC_LONG_SG.txt")


def dx_in_cms(dotted):
    return dotted.replace(".", "") in CMS_DX


def proc_name(dotted):
    return CMS_SG[dotted.replace(".", "")]


# =============================================================================
# REFERENCE LISTS (all fictional combinations)
# =============================================================================
GIVEN_M = ["Thabo", "Sipho", "Bongani", "Mpho", "Kagiso", "Themba", "Tshepo", "Sibusiso",
           "Lwazi", "Lungelo", "Mandla", "Siyabonga", "Tumelo", "Katlego", "Neo", "Teboho",
           "Vusi", "Andile", "Musa", "Jabulani", "Kabelo", "Lebo", "Xolani", "Zola",
           "Johan", "Pieter", "Willem", "Riaan", "Hendrik", "Jacques", "Craig", "Ryan",
           "Brandon", "Ashwin", "Ravi", "Pravin", "Yusuf", "Ahmed", "Ebrahim", "Tariq",
           "Lucky", "Given", "Blessing", "Gift", "Simon", "Peter", "David", "Michael"]
GIVEN_F = ["Lerato", "Nomvula", "Zanele", "Lindiwe", "Ayanda", "Nandi", "Palesa", "Karabo",
           "Naledi", "Thandeka", "Nokuthula", "Busisiwe", "Refilwe", "Dineo", "Mbali",
           "Nthabiseng", "Precious", "Thandi", "Zodwa", "Khanyisile", "Boitumelo", "Puleng",
           "Annelie", "Marike", "Charlene", "Elmarie", "Sanet", "Michelle", "Megan", "Chantelle",
           "Priya", "Kavitha", "Shanthi", "Fatima", "Zainab", "Ayesha", "Faith", "Grace",
           "Patience", "Mercy", "Sarah", "Ruth", "Anna", "Elizabeth", "Joyce", "Tsakani"]
SURNAMES = ["Dlamini", "Nkosi", "Ndlovu", "Khumalo", "Mokoena", "Mahlangu", "Mthembu", "Zulu",
            "Sithole", "Molefe", "Mabaso", "Ngcobo", "Shabalala", "Mkhize", "Radebe", "Cele",
            "Nxumalo", "Tshabalala", "Modise", "Motaung", "Masilela", "Baloyi", "Maluleke",
            "Chauke", "Mathebula", "Ngwenya", "Hlongwane", "Mazibuko", "Phiri", "Sibiya",
            "Botha", "van der Merwe", "Pretorius", "Nel", "Venter", "du Plessis", "Coetzee",
            "Joubert", "Steyn", "Kruger", "Naidoo", "Pillay", "Govender", "Moodley", "Reddy",
            "Smith", "Jacobs", "Williams", "Adams", "Petersen", "Hendricks", "Mohamed",
            "Cassim", "Essop", "Mokwena", "Maseko", "Zwane", "Mnisi", "Lekganyane", "Moloi"]
STREETS = ["Vilakazi Street", "Main Road", "Church Street", "Commissioner Street",
           "Beyers Naude Drive", "Rivonia Road", "Louis Botha Avenue", "Jan Smuts Avenue",
           "Klipspruit Valley Road", "Chris Hani Road", "Mooi Street", "Protea Street",
           "Jacaranda Crescent", "Acacia Lane", "Marula Close", "Umthombo Street"]
SUBURBS = [("Soweto", "1804"), ("Alexandra", "2090"), ("Tembisa", "1632"), ("Randburg", "2194"),
           ("Roodepoort", "1724"), ("Germiston", "1401"), ("Benoni", "1501"), ("Boksburg", "1459"),
           ("Kempton Park", "1619"), ("Midrand", "1685"), ("Diepsloot", "2189"),
           ("Katlehong", "1431"), ("Thokoza", "1426"), ("Lenasia", "1827"), ("Mamelodi", "0122")]
MEDICAL_AIDS = ["Ubuntu Health Scheme", "Highveld Medical Aid", "Protea Med",
                "Karoo Care Fund", "Jacaranda Health Plan"]
ALLERGIES = ["NKDA"] * 6 + ["Penicillin", "Sulfa drugs", "Aspirin", "Latex", "Codeine"]
HOME_MEDS = ["None", "None", "Metformin 500mg BD", "Amlodipine 5mg OD", "Enalapril 10mg OD",
             "TLD (tenofovir/lamivudine/dolutegravir) OD", "Salbutamol inhaler PRN",
             "Simvastatin 20mg nocte", "Insulin, biphasic, BD", "Hydrochlorothiazide 12.5mg OD"]

UNIT_WARDS = {
    "ED": ["Casualty Resus", "Casualty Majors", "Casualty Minors"],
    "ICU": ["ICU Level 4", "ICU Level 5"],
    "CCU": ["Coronary Care Unit"],
    "MED": ["Ward 21 (Medical)", "Ward 22 (Medical)", "Ward 23 (Medical)", "Ward 24 (Medical)"],
    "SURG": ["Ward 9 (Surgical)", "Ward 10 (Orthopaedic)", "Ward 11 (Surgical)"],
    "NEO": ["Neonatal Ward"],
}
BODY_PART = {
    "Chest X-Ray": "Chest", "Portable Chest X-Ray": "Chest", "CT Chest": "Chest",
    "Echocardiogram": "Heart", "CT Coronary Angiography": "Heart", "CT Head": "Head",
    "MRI Brain": "Head", "X-Ray Femur": "Femur", "X-Ray Pelvis": "Pelvis",
    "X-Ray Knee": "Knee", "Abdominal Ultrasound": "Abdomen", "CT Abdomen": "Abdomen",
    "Renal Ultrasound": "Kidneys", "MRI Lumbar Spine": "Lumbar spine",
    "X-Ray Lumbar Spine": "Lumbar spine",
}

# =============================================================================
# CLINICAL SCENARIOS
# Each admission follows one scenario. Path tokens: ED, ICU, CCU, MED, SURG, NEO
# are unit stays in order; OP = theatre (procedure) between two stays.
# =============================================================================


def S(**kw):
    kw.setdefault("secondary", [])
    kw.setdefault("imaging", [])
    kw.setdefault("img_p", 0.0)
    kw.setdefault("procs", [])
    kw.setdefault("proc_p", 0.0)
    kw.setdefault("rehab_p", 0.03)
    kw.setdefault("findings", [])
    return kw


SCENARIOS = [
    S(key="mi", weight=7, acuity=3, cats={"Casualty": 85, "Urgent": 15},
      complaints=["Central chest pain radiating to left arm", "Crushing chest pain with sweating",
                  "Chest tightness and shortness of breath"],
      symptoms="Chest pain, diaphoresis, nausea", query="ACS",
      paths=[(5, ["ED", "CCU", "MED"]), (2, ["ED", "CCU"]), (1, ["ED", "ICU", "CCU", "MED"]),
             (1, ["ED", "OP", "ICU", "CCU", "MED"]), (2, ["ED", "MED"])],
      primary=["410.71", "410.91", "411.1"],
      secondary=["414.01", "401.9", "272.4", "250.00", "305.1", "427.31"],
      imaging=["Chest X-Ray", "Echocardiogram", "CT Coronary Angiography"], img_p=0.8,
      procs=["00.66", "36.15"], proc_p=0.35,
      findings=["Regional wall motion abnormality, inferior wall.", "Mild cardiomegaly.",
                "Significant stenosis of the left anterior descending artery."],
      meds="Aspirin 100mg OD, Clopidogrel 75mg OD, Atorvastatin 40mg nocte"),
    S(key="hf", weight=6, acuity=2, cats={"Casualty": 80, "Urgent": 20},
      complaints=["Shortness of breath and swollen legs", "Breathless when lying flat"],
      symptoms="Dyspnoea, orthopnoea, bilateral leg oedema", query="CCF",
      paths=[(4, ["ED", "MED"]), (2, ["ED", "CCU", "MED"]), (1, ["ED", "ICU", "CCU", "MED"])],
      primary=["428.0", "427.31"], secondary=["401.9", "414.01", "585.9", "250.00", "276.51"],
      imaging=["Chest X-Ray", "Echocardiogram", "Portable Chest X-Ray"], img_p=0.85,
      findings=["Cardiomegaly with pulmonary venous congestion.", "Bilateral pleural effusions.",
                "Reduced ejection fraction, estimated 30%."],
      meds="Furosemide 40mg OD, Enalapril 10mg BD, Carvedilol 6.25mg BD"),
    S(key="pneumonia", weight=9, acuity=2, cats={"Casualty": 85, "Urgent": 15},
      complaints=["Fever and productive cough", "Cough with fever and chest pain"],
      symptoms="Fever, productive cough, pleuritic chest pain", query="pneumonia",
      paths=[(6, ["ED", "MED"]), (2, ["ED", "ICU", "MED"]), (1, ["ED", "ICU"])],
      primary=["486", "481"], secondary=["042", "491.21", "401.9", "305.1", "276.51"],
      imaging=["Chest X-Ray", "Portable Chest X-Ray", "CT Chest"], img_p=0.9,
      procs=["33.24"], proc_p=0.05,
      findings=["Right lower lobe consolidation in keeping with pneumonia.",
                "Left lower lobe consolidation.", "Patchy bilateral airspace opacities."],
      meds="Amoxicillin-clavulanate 875mg BD x7d, Paracetamol 1g QID PRN"),
    S(key="tb", weight=6, acuity=2, cats={"Casualty": 50, "Urgent": 50},
      complaints=["Chronic cough, night sweats and weight loss", "Coughing blood for two weeks"],
      symptoms="Cough >2 weeks, night sweats, weight loss, haemoptysis", query="pulmonary TB",
      paths=[(5, ["ED", "MED"]), (1, ["MED"])],
      primary=["011.90"], secondary=["042", "285.9", "276.51", "303.90"],
      imaging=["Chest X-Ray", "CT Chest"], img_p=0.9, procs=["33.24"], proc_p=0.12,
      findings=["Upper lobe cavitation, consistent with pulmonary tuberculosis.",
                "Miliary nodular pattern."],
      meds="RHZE fixed-dose combination daily, Pyridoxine 25mg OD"),
    S(key="sepsis", weight=5, acuity=3, cats={"Casualty": 100},
      complaints=["Fever, confusion and low blood pressure", "Rigors and drowsiness"],
      symptoms="Fever, rigors, confusion, hypotension", query="sepsis",
      paths=[(4, ["ED", "ICU", "MED"]), (2, ["ED", "ICU"]), (1, ["ED", "MED"])],
      primary=["038.9", "995.91"], secondary=["599.0", "042", "584.9", "250.00", "486"],
      imaging=["Chest X-Ray", "Abdominal Ultrasound", "Portable Chest X-Ray"], img_p=0.8,
      procs=["54.91"], proc_p=0.08,
      findings=["No focal consolidation.", "Small intra-abdominal collection."],
      meds="Ceftriaxone 1g OD x7d (completed in hospital), Paracetamol 1g QID PRN"),
    S(key="copd", weight=5, acuity=2, cats={"Casualty": 90, "Urgent": 10},
      complaints=["Wheezing and shortness of breath", "Worsening breathlessness"],
      symptoms="Wheeze, dyspnoea, cough", query="exacerbation of airways disease",
      paths=[(5, ["ED", "MED"]), (1, ["ED", "ICU", "MED"])],
      primary=["491.21", "493.92"], secondary=["305.1", "401.9", "428.0"],
      imaging=["Chest X-Ray"], img_p=0.6,
      findings=["Hyperinflated lungs, no consolidation."],
      meds="Budesonide/formoterol inhaler BD, Prednisone 40mg OD x5d"),
    S(key="dka", weight=4, acuity=3, cats={"Casualty": 100},
      complaints=["Vomiting, abdominal pain and drowsiness", "Excessive thirst and confusion"],
      symptoms="Polyuria, vomiting, abdominal pain, Kussmaul breathing", query="DKA",
      paths=[(3, ["ED", "ICU", "MED"]), (3, ["ED", "MED"])],
      primary=["250.13"], secondary=["276.51", "599.0"],
      imaging=["Chest X-Ray"], img_p=0.3, findings=["No acute cardiopulmonary abnormality."],
      meds="Insulin, basal-bolus regimen, Glucose meter"),
    S(key="stroke", weight=5, acuity=3, cats={"Casualty": 100},
      complaints=["Sudden weakness on the right side", "Slurred speech and facial droop"],
      symptoms="Hemiparesis, dysarthria, facial droop", query="CVA",
      paths=[(5, ["ED", "MED"]), (1, ["ED", "ICU", "MED"])],
      primary=["434.91", "436"], secondary=["401.9", "427.31", "272.4", "250.00"],
      imaging=["CT Head", "MRI Brain"], img_p=0.95, rehab_p=0.35,
      findings=["Acute left MCA territory infarct.", "No haemorrhage. Early ischaemic change."],
      meds="Aspirin 100mg OD, Atorvastatin 40mg nocte, Amlodipine 5mg OD"),
    S(key="mva_fracture", weight=7, acuity=3, cats={"Casualty": 100},
      complaints=["Motor vehicle accident, painful deformed thigh", "Hit by car, unable to bear weight"],
      symptoms="Thigh pain, deformity, unable to bear weight", query="femur fracture",
      paths=[(4, ["ED", "OP", "SURG"]), (2, ["ED", "OP", "ICU", "SURG"]),
             (1, ["ED", "ICU", "OP", "SURG"])],
      primary=["821.01", "820.8"], secondary=["E812.0", "850.11", "285.9"],
      imaging=["X-Ray Femur", "X-Ray Pelvis", "CT Head"], img_p=0.95,
      procs=["79.35"], proc_p=1.0, rehab_p=0.4,
      findings=["Displaced mid-shaft femoral fracture.", "Fracture of the femoral neck."],
      meds="Enoxaparin 40mg SC OD x28d, Tramadol 50mg QID PRN"),
    S(key="head_injury", weight=3, acuity=2, cats={"Casualty": 100},
      complaints=["Assaulted, head injury with brief loss of consciousness",
                  "Fell from height, headache and vomiting"],
      symptoms="Headache, vomiting, brief LOC", query="intracranial bleed",
      paths=[(3, ["ED", "MED"]), (1, ["ED", "ICU", "MED"])],
      primary=["850.11"], secondary=["E812.0", "303.90", "305.1"],
      imaging=["CT Head"], img_p=1.0,
      findings=["No intracranial haemorrhage.", "Small scalp haematoma, no fracture."],
      meds="Paracetamol 1g QID PRN"),
    S(key="appendicitis", weight=5, acuity=2, cats={"Casualty": 80, "Urgent": 20},
      complaints=["Right lower abdominal pain and vomiting", "Abdominal pain moving to right side"],
      symptoms="RIF pain, anorexia, vomiting, low-grade fever", query="appendicitis",
      paths=[(1, ["ED", "SURG"])],
      primary=["540.9"], imaging=["Abdominal Ultrasound", "CT Abdomen"], img_p=0.85,
      procs=["47.01"], proc_p=1.0,
      findings=["Non-compressible dilated appendix.", "Inflamed appendix, no perforation."],
      meds="Paracetamol 1g QID PRN, Ibuprofen 400mg TDS x3d"),
    S(key="cholecystitis", weight=4, acuity=2, cats={"Urgent": 50, "Casualty": 50},
      complaints=["Upper right abdominal pain after meals", "Severe upper abdominal pain and fever"],
      symptoms="RUQ pain, nausea, fever", query="cholecystitis",
      paths=[(3, ["ED", "SURG"]), (1, ["SURG"])],
      primary=["574.00"], secondary=["278.00", "250.00"],
      imaging=["Abdominal Ultrasound"], img_p=0.95, procs=["51.23"], proc_p=0.8,
      findings=["Gallstones with thickened gallbladder wall.", "Positive sonographic Murphy sign."],
      meds="Paracetamol 1g QID PRN"),
    S(key="gastro", weight=6, acuity=1, cats={"Casualty": 100},
      complaints=["Diarrhoea and vomiting", "Watery stools for three days"],
      symptoms="Diarrhoea, vomiting, dehydration", query="gastroenteritis",
      paths=[(1, ["ED", "MED"])],
      primary=["558.9"], secondary=["276.51", "042"],
      imaging=["Abdominal Ultrasound"], img_p=0.15, findings=["No acute abdominal abnormality."],
      meds="Oral rehydration solution, Loperamide 2mg PRN"),
    S(key="hip_oa", weight=3, acuity=1, cats={"Booked": 100},
      complaints=["Elective total hip replacement", "Chronic hip pain, booked for surgery"],
      symptoms="Chronic hip pain", query="pre-operative assessment",
      paths=[(4, ["SURG"]), (1, ["SURG", "OP", "ICU", "SURG"])],
      primary=["715.15"], secondary=["401.9", "278.00"],
      imaging=["X-Ray Pelvis"], img_p=0.9, procs=["81.51"], proc_p=1.0, rehab_p=0.2,
      findings=["Severe joint space narrowing of the hip.", "Prosthesis in satisfactory position."],
      meds="Enoxaparin 40mg SC OD x35d, Paracetamol 1g QID"),
    S(key="knee_oa", weight=3, acuity=1, cats={"Booked": 100},
      complaints=["Elective total knee replacement", "Knee pain, booked for arthroplasty"],
      symptoms="Chronic knee pain", query="pre-operative assessment",
      paths=[(4, ["SURG"]), (1, ["SURG", "OP", "ICU", "SURG"])],
      primary=["715.16"], secondary=["401.9", "278.00", "250.00"],
      imaging=["X-Ray Knee"], img_p=0.9, procs=["81.54"], proc_p=1.0, rehab_p=0.2,
      findings=["Tricompartmental osteoarthritis.", "Prosthesis in satisfactory position."],
      meds="Enoxaparin 40mg SC OD x14d, Paracetamol 1g QID"),
    S(key="hernia", weight=3, acuity=1, cats={"Booked": 100},
      complaints=["Elective inguinal hernia repair"], symptoms="Groin swelling",
      query="hernia", paths=[(1, ["SURG"])], primary=["550.90"], secondary=["305.1"],
      procs=["53.00"], proc_p=1.0, meds="Paracetamol 1g QID PRN"),
    S(key="cataract", weight=3, acuity=1, cats={"Day Clinic": 100},
      complaints=["Day surgery: cataract removal"], symptoms="Blurred vision",
      query="cataract", paths=[(1, [])], primary=["366.9"], secondary=["250.00", "401.9"],
      procs=["13.41"], proc_p=1.0, meds="Chloramphenicol eye drops QID x7d"),
    S(key="lumbago", weight=2, acuity=1, cats={"Day Clinic": 100},
      complaints=["Lower back pain, outpatient imaging"], symptoms="Lower back pain",
      query="disc prolapse", paths=[(1, [])], primary=["724.2"],
      imaging=["MRI Lumbar Spine", "X-Ray Lumbar Spine"], img_p=1.6,
      findings=["L4/5 disc bulge without nerve root compression.", "Mild degenerative change."],
      meds="Ibuprofen 400mg TDS x5d"),
    S(key="uti_aki", weight=4, acuity=2, cats={"Urgent": 50, "Casualty": 50},
      complaints=["Painful urination and fever", "Reduced urine output and swelling"],
      symptoms="Dysuria, fever, flank pain", query="pyelonephritis / AKI",
      paths=[(1, ["ED", "MED"])],
      primary=["599.0", "584.9"], secondary=["250.00", "401.9", "585.9"],
      imaging=["Renal Ultrasound"], img_p=0.6,
      findings=["Normal-sized kidneys, no hydronephrosis.", "Mild right hydronephrosis."],
      meds="Ciprofloxacin 500mg BD x7d"),
    S(key="malaria", weight=2, acuity=2, cats={"Casualty": 100},
      complaints=["Fever and headache after travel to Mozambique", "Cyclical fevers and body aches"],
      symptoms="Fever, headache, myalgia", query="malaria",
      paths=[(4, ["ED", "MED"]), (1, ["ED", "ICU", "MED"])],
      primary=["084.6"], secondary=["285.9", "276.51"],
      meds="Artemether-lumefantrine (completed), Paracetamol 1g QID PRN"),
]
NEWBORN = S(key="newborn", weight=0, acuity=1, cats={"Neonatal": 100},
            complaints=["Born in hospital"], symptoms="", query="newborn",
            paths=[(5, ["NEO"]), (1, ["ICU", "NEO"])], primary=["V30.00"], meds="None")

TRAUMA_KEYS = {"mva_fracture", "head_injury"}

# =============================================================================
# SMALL HELPERS
# =============================================================================
ENTITY_ID = {"staff": "@staffNo", "patient": "@patientNo", "admission": "@admissionNo",
             "triage": "@triageNo", "stay": "@stayNo", "dx": "@dxNo", "order": "@requestNo",
             "imaging": "@imagingNo", "proc": "@procNo", "discharge": "@dischargeNo",
             "note": "@noteNo"}
CHILD_KEYS = [("_triage", "triage"), ("_stays", "stay"), ("_dx", "dx"), ("_orders", "order"),
              ("_procs", "proc"), ("_discharge", "discharge")]


def new_rec(entity):
    return {"_entity": entity, "_dt": {}}


def floor_min(dt):
    return dt.replace(second=0, microsecond=0)


def set_dt(rec, field, dt, fmt=DT_FMT):
    if dt is None:
        rec[field] = None
        rec["_dt"][field] = None
        return
    if isinstance(dt, datetime):
        dt = floor_min(dt)
    rec[field] = dt.strftime(fmt)
    rec["_dt"][field] = dt


def get_dt(rec, field):
    return rec["_dt"].get(field)


def mins(a, b):
    return timedelta(minutes=rng.uniform(a, b))


def hrs(a, b):
    return timedelta(hours=rng.uniform(a, b))


def pick_w(weighted):
    """weighted: dict value->weight or list of (weight, value)."""
    if isinstance(weighted, dict):
        return rng.choices(list(weighted), weights=list(weighted.values()))[0]
    return rng.choices([v for _, v in weighted], weights=[w for w, _ in weighted])[0]


def phone():
    return f"+27 {rng.choice(['60', '71', '72', '73', '76', '78', '79', '81', '82', '83'])} 555 {rng.randint(0, 9999):04d}"


def address():
    sub, code = rng.choice(SUBURBS)
    return f"{rng.randint(1, 4999)} {rng.choice(STREETS)}, {sub}, Johannesburg, {code}"


# =============================================================================
# STEP 1 - BUILD THE CLEAN WORLD
# =============================================================================


def build_staff():
    staff, used = [], set()
    plan = ([("Doctor", "Emergency Medicine")] * 8 + [("Doctor", "Internal Medicine")] * 9 +
            [("Doctor", "Cardiology")] * 4 + [("Doctor", "General Surgery")] * 5 +
            [("Doctor", "Orthopaedics")] * 4 + [("Doctor", "Critical Care")] * 4 +
            [("Doctor", "Paediatrics")] * 2 + [("Nurse", "Nursing")] * 24 +
            [("Radiographer", "Radiology")] * 10)
    for i, (role, dept) in enumerate(plan, start=1):
        while True:
            given = rng.choice(GIVEN_M + GIVEN_F)
            sur = rng.choice(SURNAMES)
            if (given, sur) not in used:
                used.add((given, sur))
                break
        s = new_rec("staff")
        s["@staffNo"] = f"S{i:03d}"
        s["Name/Given"], s["Name/Surname"] = given, sur
        s["Role"], s["Department"] = role, dept
        staff.append(s)
    return staff


STAFF = build_staff()
DOCTORS = [s["@staffNo"] for s in STAFF if s["Role"] == "Doctor"]
SURGEONS = [s["@staffNo"] for s in STAFF if s["Department"] in ("General Surgery", "Orthopaedics")]
NURSES = [s["@staffNo"] for s in STAFF if s["Role"] == "Nurse"]
RADIOGRAPHERS = [s["@staffNo"] for s in STAFF if s["Role"] == "Radiographer"]

_used_names = set()


def unique_name(sex):
    pool = GIVEN_M if sex == "M" else GIVEN_F
    while True:
        g, s = rng.choice(pool), rng.choice(SURNAMES)
        if (g, s) not in _used_names:
            _used_names.add((g, s))
            return g, s


def build_patient(newborn):
    p = new_rec("patient")
    sex = rng.choice("MF")
    g, s = unique_name(sex)
    p["_sex"] = sex
    p["Name/Given"], p["Name/Surname"] = g, s
    if newborn:
        birth = datetime(2021, 2, 1) + timedelta(minutes=rng.randint(0, 60 * 24 * 1330))
        p["_birth_dt"] = floor_min(birth)
        set_dt(p, "BirthDate", birth.date(), DATE_FMT)
    else:
        year = int(rng.triangular(1935, 2017, 1968))
        set_dt(p, "BirthDate", date(year, 1, 1) + timedelta(days=rng.randint(0, 364)), DATE_FMT)
    p["Sex"] = sex if rng.random() < 0.9 else {"M": "Male", "F": "Female"}[sex]
    p["Contact/Address"] = address() if rng.random() < 0.95 else None
    p["Contact/Cell"] = phone() if rng.random() < 0.92 else None
    if rng.random() < 0.85:
        p["NextOfKin/@name"] = f"{rng.choice(GIVEN_M + GIVEN_F)} {s}"
        p["NextOfKin/@cell"] = phone()
    p["VitalStatus"] = "Living"
    p["_aid"] = rng.choice(MEDICAL_AIDS) if rng.random() < 0.45 else "None - state patient"
    p["_admissions"] = []
    return p


def unit_label(tok, sc):
    if tok == "ED":
        return "Trauma Unit" if sc["key"] in TRAUMA_KEYS and rng.random() < 0.5 else "Casualty"
    if tok == "CCU":
        return "Cardiac ICU" if rng.random() < 0.7 else "CCU"
    return {"ICU": "ICU", "MED": "Medical Ward", "SURG": "Surgical Ward", "NEO": "Neonatal Ward"}[tok]


def unit_duration(tok):
    h = {"ED": lambda: rng.uniform(2, 14),
         "ICU": lambda: rng.triangular(24, 14 * 24, 3 * 24),
         "CCU": lambda: rng.triangular(24, 12 * 24, 2.5 * 24),
         "MED": lambda: rng.triangular(24, 12 * 24, 3 * 24),
         "SURG": lambda: rng.triangular(20, 10 * 24, 2.5 * 24),
         "NEO": lambda: rng.uniform(24, 96)}[tok]()
    return timedelta(hours=h)


def transfer_reason(prev, tok, after_op):
    if prev is None:
        return "Post-operative care" if after_op else None
    if after_op:
        return "Post-operative care"
    if tok in ("ICU", "CCU"):
        return "Admitted from Casualty - critical" if prev == "ED" else "Clinical deterioration"
    if prev in ("ICU", "CCU"):
        return "Stepped down - stable"
    if prev == "ED":
        return "Admitted from Casualty"
    return "Bed availability"


def make_stay(tok, start, end, prev, after_op, sc):
    s = new_rec("stay")
    s["_unit"] = tok
    s["@doctor"] = rng.choice(DOCTORS)
    s["Unit"] = unit_label(tok, sc)
    s["Ward"] = rng.choice(UNIT_WARDS[tok])
    if tok == "ED":
        s["Room"], s["Bed"] = f"Bay {rng.randint(1, 12)}", str(rng.randint(1, 4))
    else:
        s["Room"], s["Bed"] = f"R{rng.randint(1, 6)}{rng.randint(1, 30):02d}", f"B{rng.randint(1, 6)}"
    set_dt(s, "InDT", start)
    set_dt(s, "OutDT", end)
    s["TransferReason"] = transfer_reason(prev, tok, after_op)
    return s


def make_proc(sc, when):
    p = new_rec("proc")
    code = rng.choice(sc["procs"])
    p["@surgeon"] = rng.choice(SURGEONS) if code not in ("13.41", "33.24", "54.91") else rng.choice(DOCTORS)
    p["ProcCode"] = code
    p["ProcName"] = proc_name(code)
    set_dt(p, "ProcDT", when)
    return p


SATS_VITALS = {
    "Red": dict(pulse=(115, 150), rr=(24, 36), spo2=(80, 90), temp=(38.6, 40.2), sbp=(75, 95), pain=(6, 10)),
    "Orange": dict(pulse=(100, 125), rr=(20, 28), spo2=(88, 94), temp=(37.8, 39.2), sbp=(95, 165), pain=(5, 9)),
    "Yellow": dict(pulse=(85, 110), rr=(16, 24), spo2=(92, 97), temp=(36.8, 38.4), sbp=(110, 150), pain=(3, 7)),
    "Green": dict(pulse=(60, 95), rr=(12, 18), spo2=(96, 100), temp=(36.2, 37.4), sbp=(110, 140), pain=(0, 4)),
}
SATS_BY_ACUITY = {3: {"Red": 45, "Orange": 45, "Yellow": 10},
                  2: {"Red": 10, "Orange": 40, "Yellow": 40, "Green": 10},
                  1: {"Orange": 10, "Yellow": 40, "Green": 50}}


def make_triage(sc, when):
    t = new_rec("triage")
    colour = pick_w(SATS_BY_ACUITY[sc["acuity"]])
    v = SATS_VITALS[colour]
    t["@nurse"] = rng.choice(NURSES)
    set_dt(t, "AssessedDT", when)
    sbp = rng.randint(*v["sbp"])
    t["BP"] = f"{sbp}/{int(sbp * rng.uniform(0.58, 0.7))}"
    t["Pulse"] = str(rng.randint(*v["pulse"]))
    t["RespRate"] = str(rng.randint(*v["rr"]))
    t["TempC"] = f"{rng.uniform(*v['temp']):.1f}"
    t["SpO2"] = str(rng.randint(*v["spo2"]))
    t["Pain"] = str(rng.randint(*v["pain"]))
    t["Symptoms"] = sc["symptoms"]
    t["Allergies"] = rng.choice(ALLERGIES)
    t["CurrentMeds"] = rng.choice(HOME_MEDS)
    t["SATS"] = colour
    return t


def make_dx(code, kind, when):
    d = new_rec("dx")
    d["@doctor"] = rng.choice(DOCTORS)
    if kind == "primary":
        d["@kind"] = "Principal" if rng.random() < 0.85 else "Primary"
    else:
        d["@kind"] = "Additional" if rng.random() < 0.8 else "Secondary"
    d["_primary"] = kind == "primary"
    d["Code"] = code
    set_dt(d, "DxDT", when)
    return d


def make_order(sc, modality, requested, perform_by, active):
    o = new_rec("order")
    o["@doctor"] = rng.choice(DOCTORS)
    o["@priority"] = pick_w({"Urgent": 50, "STAT": 30, "Routine": 20} if sc["acuity"] == 3
                            else {"Routine": 70, "Urgent": 30})
    set_dt(o, "RequestedDT", requested)
    o["Reason"] = f"{modality}: query {sc['query']}"
    o["_imaging"] = []
    room = (perform_by - requested).total_seconds() / 60 if perform_by else 360
    if room >= 25 and rng.random() < 0.92:
        im = new_rec("imaging")
        im["@radiographer"] = rng.choice(RADIOGRAPHERS)
        im["Modality"] = modality
        im["BodyPart"] = BODY_PART[modality]
        set_dt(im, "PerformedDT", requested + mins(20, min(360, room - 5)))
        im["Status"] = "Reported"
        im["ImageRef"] = f"PACS/GPH/{requested.year}/{rng.randint(100000, 999999)}"
        im["Report"] = rng.choice(sc["findings"] + ["No acute abnormality detected."])
        o["_imaging"].append(im)
        o["Status"] = "Completed"
    else:
        o["Status"] = "Pending" if active else "Cancelled"
    return o


def rand_between(a, b):
    return a + timedelta(seconds=rng.uniform(0, max(0.0, (b - a).total_seconds())))


def build_admission(patient, admit, sc, category, active, died):
    a = new_rec("admission")
    a["_sc"] = sc
    set_dt(a, "AdmitDT", admit)
    admit = get_dt(a, "AdmitDT")
    label = category
    if category == "Casualty" and rng.random() < 0.1:
        label = "Emergency"
    elif category == "Booked" and rng.random() < 0.2:
        label = "Elective"
    a["Category"] = label
    a["_category"] = category
    a["ArrivedVia"] = {"Casualty": pick_w({"Ambulance (EMS)": 45, "Walk-in": 40, "Referred by clinic": 15}),
                       "Urgent": pick_w({"Referred by clinic": 50, "Referred by GP": 35, "Walk-in": 15}),
                       "Booked": "Booked admission", "Day Clinic": "Booked admission",
                       "Neonatal": "Born in hospital"}[category]
    a["Complaint"] = rng.choice(sc["complaints"])
    a["MedicalAid"] = patient["_aid"]

    # ---- unit stays and theatre -------------------------------------------
    tokens = pick_w(sc["paths"])
    cursor = admit + (mins(10, 40) if tokens and tokens[0] == "ED" else mins(15, 60))
    if category == "Neonatal":
        cursor = admit + mins(5, 30)
    stays, procs, prev, after_op = [], [], None, False
    for tok in tokens:
        if tok == "OP":
            pdt = cursor + mins(30, 120)
            procs.append(make_proc(sc, pdt))
            cursor = get_dt(procs[-1], "ProcDT") + mins(120, 240)
            after_op = True
            continue
        end = cursor + unit_duration(tok)
        stays.append(make_stay(tok, cursor, end, prev, after_op, sc))
        cursor = get_dt(stays[-1], "OutDT")
        prev, after_op = tok, False
    end_dt = (admit + hrs(4, 8)) if not tokens else cursor

    if sc["procs"] and "OP" not in tokens and rng.random() < sc["proc_p"]:
        if not tokens:
            procs.append(make_proc(sc, admit + hrs(1, 3)))
        else:
            cands = [s for s in stays if s["_unit"] != "ED"]
            if cands:
                s = rng.choice(cands)
                span = (get_dt(s, "OutDT") - get_dt(s, "InDT")).total_seconds() / 3600
                if span > 6:
                    procs.append(make_proc(sc, get_dt(s, "InDT") + hrs(3, min(30, span - 2))))

    # Admissions still running at the export time become active admissions.
    if not active and end_dt >= EXPORT_DT - timedelta(hours=2):
        active = True
    if active:
        died = False
        stays = [s for s in stays if get_dt(s, "InDT") < EXPORT_DT - timedelta(hours=1)]
        if stays:
            set_dt(stays[-1], "OutDT", None)
        procs = [p for p in procs if get_dt(p, "ProcDT") < EXPORT_DT - timedelta(hours=1)]
        end_dt = None
    bound = end_dt or EXPORT_DT
    a["_active"], a["_died"], a["_end"] = active, died, end_dt
    a["Status"] = (rng.choice(["Admitted", "In Ward"]) if active
                   else "Deceased" if died else "Discharged")

    # ---- triage ------------------------------------------------------------
    triage = []
    if category in ("Casualty", "Urgent") and rng.random() < (0.97 if category == "Casualty" else 0.8):
        triage.append(make_triage(sc, admit + mins(3, 25)))

    # ---- diagnoses ---------------------------------------------------------
    span_h = (bound - admit).total_seconds() / 3600
    dxs = [make_dx(rng.choice(sc["primary"]), "primary",
                   admit + hrs(0.5, max(0.6, min(8, span_h * 0.5))))]
    n_sec = min(len(sc["secondary"]), rng.choices([0, 1, 2], weights=[40, 40, 20])[0])
    for code in rng.sample(sc["secondary"], n_sec):
        dxs.append(make_dx(code, "secondary", rand_between(admit + mins(30, 40), bound - mins(30, 40))))

    # ---- imaging requests --------------------------------------------------
    orders = []
    if sc["imaging"] and rng.random() < sc["img_p"] * ORDER_RATE:
        for _ in range(1 + (rng.random() < 0.2)):
            lo, hi = admit + mins(20, 40), bound - timedelta(hours=2)
            if hi > lo:
                req = rand_between(lo, hi)
                orders.append(make_order(sc, rng.choice(sc["imaging"]), req, bound, active))
    for p in procs:     # pre-operative imaging on the same day as surgery
        pdt = get_dt(p, "ProcDT")
        if sc["imaging"] and rng.random() < 0.5:
            req = pdt - hrs(2, 5)
            if req.date() == pdt.date() and req > admit + mins(10, 15):
                orders.append(make_order(sc, sc["imaging"][0], req, pdt - mins(15, 20), active))

    # ---- discharge ---------------------------------------------------------
    discharge = []
    if not active:
        d = new_rec("discharge")
        d["@doctor"] = rng.choice(DOCTORS)
        set_dt(d, "DischargeDT", end_dt)
        if died:
            d["Destination"] = "Deceased" if rng.random() < 0.75 else "RIP"
            d["Condition"], d["Medication"], d["FollowUp"], d["Appointments"] = "Deceased", None, None, None
        else:
            r = rng.random()
            d["Destination"] = ("Rehab Facility" if r < sc["rehab_p"] else
                                "Transfer Out" if r < sc["rehab_p"] + 0.05 else "Home")
            d["Condition"] = rng.choice(["Stable", "Improved", "Recovered"])
            d["Medication"] = sc["meds"]
            d["FollowUp"] = rng.choice(["Return to clinic in 2 weeks", "GP follow-up in 1 week",
                                        "Return if symptoms worsen", "Clinic follow-up in 6 weeks"])
            d["Appointments"] = (f"Outpatient clinic {(end_dt + timedelta(days=rng.randint(14, 42))):%Y/%m/%d}"
                                 if rng.random() < 0.7 else None)
        discharge.append(d)

    # ---- clinical notes (flat file) ----------------------------------------
    notes = []
    first_in = get_dt(stays[0], "InDT") if stays else admit
    if category == "Casualty" and rng.random() < 0.35:
        n = new_rec("note")
        n["_adm"] = a
        n["@author"] = rng.choice(DOCTORS)
        n["Type"] = "Casualty Assessment"
        set_dt(n, "WrittenDT", first_in + mins(20, 90))
        n["Text"] = (f"Presented with {a['Complaint'].lower()}. "
                     f"{('SATS ' + triage[0]['SATS'] + '. ') if triage else ''}"
                     f"Working diagnosis: {sc['query']}. Admit for further management.")
        n["PlannedInvestigations"] = ", ".join(sc["imaging"][:2]) if sc["imaging"] else None
        notes.append(n)
    if span_h > 30 and rng.random() < 0.28:
        n = new_rec("note")
        n["_adm"] = a
        n["@author"] = rng.choice(DOCTORS)
        n["Type"] = rng.choice(["Ward Round", "Progress"])
        set_dt(n, "WrittenDT", rand_between(admit + timedelta(hours=12), bound - timedelta(hours=6)))
        n["Text"] = rng.choice(["Comfortable overnight, vitals stable. Continue current management.",
                                f"Responding to treatment for {sc['query']}. Continue plan.",
                                "Mobilising with physiotherapy. Plan discharge in 1-2 days."])
        n["PlannedInvestigations"] = None
        notes.append(n)
    if not active and rng.random() < 0.55:
        n = new_rec("note")
        n["_adm"] = a
        n["@author"] = discharge[0]["@doctor"]
        n["Type"] = "Discharge Summary"
        set_dt(n, "WrittenDT", max(admit + mins(5, 10), end_dt - mins(30, 120)))
        if died:
            course = "Patient demised despite resuscitation efforts."
        elif procs:
            course = rng.choice(["Uncomplicated post-operative recovery.",
                                 "Procedure successful, good recovery on the ward.",
                                 "Wound healing well, discharged home."])
        else:
            course = rng.choice(["Good recovery, discharged home.", "Condition improved on treatment.",
                                 "Stable at discharge; recovery expected to continue at home.",
                                 "Slow but steady recovery.", "Symptoms resolved."])
        n["Text"] = (f"Admitted with {a['Complaint'].lower()}. "
                     f"Final diagnosis: {CMS_DX[dxs[0]['Code'].replace('.', '')]}. {course}")
        n["PlannedInvestigations"] = None
        notes.append(n)

    a["_triage"], a["_stays"], a["_dx"] = triage, stays, dxs
    a["_orders"], a["_procs"], a["_discharge"] = orders, procs, discharge
    return a, notes


def build_world():
    patients, notes = [], []
    for i in range(N_PATIENTS):
        newborn = i < N_NEWBORNS
        p = build_patient(newborn)
        patients.append(p)
        k = (1 + (rng.random() < 0.3)) if newborn else rng.choices(range(7), weights=[6, 50, 24, 10, 6, 3, 1])[0]
        if k == 0:
            continue
        dob = get_dt(p, "BirthDate")
        earliest = max(WINDOW_START, datetime(dob.year, dob.month, dob.day) + timedelta(days=30))
        starts = sorted(rand_between(earliest, LAST_ADMIT) for _ in range(k))
        active = rng.random() < 0.06
        died = not active and rng.random() < 0.04
        prev_end = None
        for j in range(k):
            last = j == k - 1
            if newborn and j == 0:
                sc, admit = NEWBORN, p["_birth_dt"]
            else:
                pool = SCENARIOS
                if last and died:
                    pool = [s for s in SCENARIOS if s["acuity"] == 3]
                if last and active:
                    pool = [s for s in SCENARIOS if "Day Clinic" not in s["cats"]]
                sc = rng.choices(pool, weights=[s["weight"] for s in pool])[0]
                admit = starts[j]
                if last and active:
                    admit = EXPORT_DT - hrs(6, 12 * 24)
                if prev_end and admit < prev_end + timedelta(days=2):
                    admit = prev_end + timedelta(days=rng.uniform(2, 40))
                if admit > EXPORT_DT - timedelta(hours=6):
                    break
            category = pick_w(sc["cats"])
            if category in ("Booked", "Day Clinic"):
                admit = datetime(admit.year, admit.month, admit.day) + hrs(6, 10)
            a, a_notes = build_admission(p, admit, sc, category, last and active, last and died)
            p["_admissions"].append(a)
            notes.extend(a_notes)
            if a["_active"]:
                break
            prev_end = a["_end"]
        if any(a["_died"] for a in p["_admissions"]):
            p["VitalStatus"] = "Deceased"
    rng.shuffle(patients)      # patient numbers are not in any meaningful order
    return {"staff": STAFF, "patients": patients, "notes": notes}


# =============================================================================
# IDs, flattening, cloning
# =============================================================================
ID_FORMAT = {"patient": "P{:04d}", "admission": "A{:05d}", "triage": "T{:05d}",
             "stay": "W{:05d}", "dx": "D{:05d}", "order": "R{:05d}", "imaging": "I{:05d}",
             "proc": "OP{:04d}", "discharge": "X{:05d}", "note": "N{:05d}"}
SORT_FIELD = {"admission": "AdmitDT", "triage": "AssessedDT", "stay": "InDT", "dx": "DxDT",
              "order": "RequestedDT", "imaging": "PerformedDT", "proc": "ProcDT",
              "discharge": "DischargeDT", "note": "WrittenDT"}


def flatten(world):
    E = {k: [] for k in ENTITY_ID}
    E["staff"] = world["staff"]
    for p in world["patients"]:
        E["patient"].append(p)
        for a in p["_admissions"]:
            a["_pat"] = p
            E["admission"].append(a)
            for key, ent in CHILD_KEYS:
                for c in a[key]:
                    c["_adm"] = a
                    E[ent].append(c)
                    if ent == "order":
                        for im in c["_imaging"]:
                            im["_adm"], im["_order"] = a, c
                            E["imaging"].append(im)
    E["note"] = world["notes"]
    return E


def assign_ids(world):
    E = flatten(world)
    for i, p in enumerate(E["patient"], start=1):
        p["@patientNo"] = ID_FORMAT["patient"].format(i)
    for ent, field in SORT_FIELD.items():
        recs = sorted(E[ent], key=lambda r: get_dt(r, field))
        for i, r in enumerate(recs, start=1):
            r[ENTITY_ID[ent]] = ID_FORMAT[ent].format(i)
    for a in E["admission"]:
        a["@ref"] = a["_pat"]["@patientNo"]
    world["notes"].sort(key=lambda n: get_dt(n, "WrittenDT"))
    for n in world["notes"]:
        n["@admission"] = n["_adm"]["@admissionNo"]


def subtree(rec):
    yield rec
    if rec["_entity"] == "patient":
        for a in rec["_admissions"]:
            yield from subtree(a)
    elif rec["_entity"] == "admission":
        for key, _ in CHILD_KEYS:
            for c in rec[key]:
                yield from subtree(c)
    elif rec["_entity"] == "order":
        for im in rec["_imaging"]:
            yield im


CONTAINER_KEYS = {"_admissions", "_triage", "_stays", "_dx", "_orders", "_procs", "_discharge", "_imaging"}


def clone(rec):
    new = {}
    for k, v in rec.items():
        if k in CONTAINER_KEYS:
            new[k] = [clone(c) for c in v]
        elif k == "_dt":
            new[k] = dict(v)
        else:
            new[k] = v
    return new


# =============================================================================
# Clean-world coverage check for the 20 Phase 1 queries
# =============================================================================


def query_coverage(world):
    E = flatten(world)
    adms = E["admission"]
    units = {id(a): [s["_unit"] for s in a["_stays"]] for a in adms}
    has_img = lambda a: any(o["_imaging"] for o in a["_orders"])
    cov = {
        "Q1 Emergency + High (Orange) triage": sum(1 for a in adms if a["_category"] == "Casualty"
                                                   and any(t["SATS"] == "Orange" for t in a["_triage"])),
        "Q2 patients with >3 admissions": sum(1 for p in E["patient"] if len(p["_admissions"]) > 3),
        "Q3 discharged without surgery": sum(1 for a in adms if a["_discharge"] and not a["_procs"]),
        "Q4 radiology + surgery same admission": sum(1 for a in adms if has_img(a) and a["_procs"]),
        "Q5 ICU/CCU stays > 7 days": sum(1 for s in E["stay"] if s["_unit"] in ("ICU", "CCU") and get_dt(s, "OutDT")
                                         and get_dt(s, "OutDT") - get_dt(s, "InDT") > timedelta(days=7)),
        "Q6 patients with no admissions": sum(1 for p in E["patient"] if not p["_admissions"]),
        "Q7 ED then ICU/CCU": sum(1 for a in adms if "ED" in units[id(a)] and
                                  any(u in ("ICU", "CCU") for u in units[id(a)][units[id(a)].index("ED") + 1:])),
        "Q10 surgery before ICU/CCU entry": sum(1 for a in adms if any(
            get_dt(p, "ProcDT") < get_dt(s, "InDT") for p in a["_procs"] for s in a["_stays"]
            if s["_unit"] in ("ICU", "CCU"))),
        "Q12 discharge summary with 'recovery'": sum(1 for n in E["note"] if n["Type"] == "Discharge Summary"
                                                     and "recovery" in n["Text"].lower()),
        "Q13 radiology without ICU/CCU": sum(1 for a in adms if has_img(a) and not
                                            any(u in ("ICU", "CCU") for u in units[id(a)])),
        "Q16 ICU and CCU in same admission": sum(1 for a in adms if {"ICU", "CCU"} <= set(units[id(a)])),
        "Q19 died in hospital": sum(1 for a in adms if a["_died"]),
        "Q20 surgery + radiology same day": sum(1 for a in adms if any(
            get_dt(p, "ProcDT").date() == get_dt(im, "PerformedDT").date()
            for p in a["_procs"] for o in a["_orders"] for im in o["_imaging"])),
        "Active (not discharged) admissions": sum(1 for a in adms if a["_active"]),
    }
    return cov


# =============================================================================
# STEP 2 - INJECT DEFECTS
# =============================================================================
planted = []
touched = set()


def rid(rec):
    return rec.get("_orig_id") or rec.get(ENTITY_ID[rec["_entity"]]) or ""


def file_of(entity):
    return {"note": "clinical_notes.xml", "staff": "staff.xml"}.get(entity, "hospital_records.xml")


def log_defect(rec, field, dtype, desc):
    planted.append({"file": file_of(rec["_entity"]), "entity": rec["_entity"], "record_id": rid(rec),
                    "field": field, "defect_type": dtype, "description": desc})


def is_free(rec):
    return id(rec) not in touched


def mark(rec, lock_subtree=False):
    for r in (subtree(rec) if lock_subtree else [rec]):
        touched.add(id(r))


def choose(recs, n, cond=lambda r: True, lock_subtree=False, label=""):
    cands = [r for r in recs if is_free(r) and cond(r)]
    if len(cands) < n:
        print(f"  warning: only {len(cands)} candidates for {label}", file=sys.stderr)
        n = len(cands)
    chosen = rng.sample(cands, n)
    for r in chosen:
        mark(r, lock_subtree)
    return chosen


def placeholder():
    return rng.choice([None, "", "N/A", "-", "Unknown", "  "])


def show(v):
    return "<element missing>" if v is None else repr(v)


def mess_text(s):
    for _ in range(20):
        f = rng.choice([str.upper, str.lower, lambda x: f"  {x} ", lambda x: f"{x}   ",
                        lambda x: x.replace(" ", "  ") if " " in x else f" {x}",
                        lambda x: x[:1].lower() + x[1:].upper()])
        out = f(s)
        if out != s:
            return out
    return f" {s} "


def inject(world):
    E = flatten(world)
    adm_children = lambda a: sum(len(a[k]) for k, _ in CHILD_KEYS)
    next_pat = len(E["patient"]) + 1

    # ---- duplicate entity: same person registered twice ---------------------
    for p in choose(E["patient"], 10, lambda p: len(p["_admissions"]) >= 2, lock_subtree=True,
                    label="duplicate_entity"):
        dup = {k: v for k, v in p.items() if k != "_admissions"}
        dup["_dt"] = dict(p["_dt"])
        dup["@patientNo"] = ID_FORMAT["patient"].format(next_pat)
        next_pat += 1
        variation = rng.choice(["cell missing", "name upper-case", "address abbreviated"])
        if variation == "cell missing":
            dup["Contact/Cell"] = None
        elif variation == "name upper-case":
            dup["Name/Given"], dup["Name/Surname"] = p["Name/Given"].upper(), p["Name/Surname"].upper()
        elif dup.get("Contact/Address"):
            dup["Contact/Address"] = (dup["Contact/Address"].replace("Street", "St")
                                      .replace("Road", "Rd").replace("Avenue", "Ave"))
        moved = p["_admissions"].pop()
        moved["@ref"] = dup["@patientNo"]
        dup["_admissions"] = [moved]
        world["patients"].append(dup)
        mark(dup)
        log_defect(dup, "@patientNo", "duplicate_entity",
                   f"Same person as {p['@patientNo']} (same name, DOB, sex) registered twice "
                   f"({variation}); admission {moved['@admissionNo']} filed under the duplicate")

    # ---- same name, different person (must NOT be merged) -------------------
    for b in choose(E["patient"], 7, label="same_name"):
        a = rng.choice([p for p in E["patient"] if p is not b and p["_sex"] == b["_sex"]
                        and get_dt(p, "BirthDate") != get_dt(b, "BirthDate")])
        old = f"{b['Name/Given']} {b['Name/Surname']}"
        b["Name/Given"], b["Name/Surname"] = a["Name/Given"], a["Name/Surname"]
        log_defect(b, "Name", "same_name_different_person",
                   f"Renamed from '{old}' to share the name of {a['@patientNo']}; different DOB "
                   f"and contact details, so a different person")

    E = flatten(world)

    # ---- malformed records ---------------------------------------------------
    for p in choose(E["patient"], 3, lambda p: len(p["_admissions"]) <= 1, lock_subtree=True, label="malformed"):
        p["_orig_id"] = p["@patientNo"]
        p["@patientNo"] = None
        log_defect(p, "@patientNo", "malformed_record", "patientNo attribute removed (record has no ID)")
    for a in choose(E["admission"], 3, lock_subtree=True, label="malformed"):
        a["_orig_id"] = a["@admissionNo"]
        bad = a["@admissionNo"][:2] + "O" + a["@admissionNo"][3:]
        a["@admissionNo"] = bad
        log_defect(a, "@admissionNo", "malformed_record",
                   f"admissionNo typed as {bad!r} (letter O, not zero); notes for this admission no longer match")
    for d in choose(E["dx"], 2, label="malformed"):
        d["_orig_id"] = d["@dxNo"]
        d["@dxNo"] = None
        log_defect(d, "@dxNo", "malformed_record", "dxNo attribute removed (record has no ID)")
    for n in choose(E["note"], 2, label="malformed"):
        n["_orig_id"] = n["@noteNo"]
        n["@noteNo"] = "N-?"
        log_defect(n, "@noteNo", "malformed_record", "noteNo is not a valid identifier ('N-?')")

    # ---- inconsistent reference: admission ref disagrees with parent --------
    for a in choose(E["admission"], 10, lock_subtree=True, label="inconsistent_ref"):
        other = rng.choice([p for p in E["patient"] if p is not a["_pat"] and p.get("@patientNo")])
        log_defect(a, "@ref", "inconsistent_reference",
                   f"Admission nested under {a['_pat']['@patientNo']} but ref says {other['@patientNo']}")
        a["@ref"] = other["@patientNo"]

    # ---- missing required values -------------------------------------------
    REQUIRED = [("patient", "BirthDate", 4, True), ("patient", "Sex", 3, True),
                ("patient", "Name/Surname", 3, True), ("admission", "AdmitDT", 4, True),
                ("admission", "Category", 4, True), ("triage", "SATS", 5, False),
                ("stay", "InDT", 4, False), ("stay", "Unit", 4, False), ("dx", "Code", 6, False),
                ("dx", "@kind", 3, False), ("imaging", "PerformedDT", 3, False),
                ("imaging", "Modality", 2, False), ("proc", "ProcName", 2, False),
                ("proc", "ProcDT", 2, False), ("discharge", "DischargeDT", 3, False),
                ("discharge", "Destination", 3, False), ("note", "Type", 3, False)]
    for ent, field, n, lock in REQUIRED:
        cond = (lambda r: len(r["_admissions"]) <= 1) if ent == "patient" else (lambda r: True)
        for r in choose(E[ent], n, cond, lock_subtree=lock, label=f"missing {field}"):
            old = r[field]
            r[field] = rng.choice([None, "", "N/A", "-", "Unknown"])
            log_defect(r, field, "missing_required", f"{show(old)} -> {show(r[field])}")

    # ---- broken references --------------------------------------------------
    max_adm = len(E["admission"])
    for n in choose(E["note"], 12, label="broken_ref"):
        bad = ID_FORMAT["admission"].format(max_adm + rng.randint(500, 9000))
        log_defect(n, "@admission", "broken_reference", f"{n['@admission']} -> {bad} (no such admission)")
        n["@admission"] = bad
    for ent, field, cnt in [("dx", "@doctor", 8), ("triage", "@nurse", 6), ("stay", "@doctor", 5),
                            ("imaging", "@radiographer", 4), ("discharge", "@doctor", 5)]:
        for r in choose(E[ent], cnt, label="broken staff ref"):
            bad = f"S{rng.randint(901, 999)}"
            log_defect(r, field, "broken_reference", f"{r[field]} -> {bad} (no such staff member)")
            r[field] = bad

    # ---- chronology errors ---------------------------------------------------
    def shift(rec, field, delta, desc):
        old = rec[field]
        set_dt(rec, field, get_dt(rec, field) + delta, DATE_FMT if field == "BirthDate" else DT_FMT)
        log_defect(rec, field, "chronology_error", f"{old} -> {rec[field]}: {desc}")

    for s in choose(E["stay"], 15, lambda s: get_dt(s, "OutDT") is not None, label="chrono stay"):
        old_in, old_out = s["InDT"], s["OutDT"]
        s["InDT"], s["OutDT"] = old_out, old_in
        s["_dt"]["InDT"], s["_dt"]["OutDT"] = s["_dt"]["OutDT"], s["_dt"]["InDT"]
        log_defect(s, "InDT/OutDT", "chronology_error", f"entry and exit swapped (exit {old_in} before entry {old_out})")
    for d in choose(E["discharge"], 8, label="chrono discharge"):
        adm_dt = get_dt(d["_adm"], "AdmitDT")
        shift(d, "DischargeDT", (adm_dt - timedelta(days=rng.uniform(1, 3))) - get_dt(d, "DischargeDT"),
              "discharge before admission")
    for im in choose(E["imaging"], 8, label="chrono imaging"):
        req = get_dt(im["_order"], "RequestedDT")
        shift(im, "PerformedDT", (req - hrs(1, 5)) - get_dt(im, "PerformedDT"), "performed before it was requested")
    for im in choose(E["imaging"], 6, lambda r: r["_adm"]["_end"] is not None, label="chrono imaging2"):
        shift(im, "PerformedDT", (im["_adm"]["_end"] + timedelta(days=rng.uniform(1, 3))) - get_dt(im, "PerformedDT"),
              "performed after discharge")
    for p in choose(E["proc"], 6, label="chrono proc"):
        shift(p, "ProcDT", (get_dt(p["_adm"], "AdmitDT") - timedelta(days=rng.uniform(1, 4))) - get_dt(p, "ProcDT"),
              "procedure before admission")
    for p in choose(E["proc"], 5, lambda r: r["_adm"]["_end"] is not None, label="chrono proc2"):
        shift(p, "ProcDT", (p["_adm"]["_end"] + timedelta(days=rng.uniform(1, 5))) - get_dt(p, "ProcDT"),
              "procedure after discharge")
    for t in choose(E["triage"], 6, label="chrono triage"):
        shift(t, "AssessedDT", -timedelta(days=1), "triage one day before admission")
    for d in choose(E["dx"], 8, lambda r: r["_adm"]["_end"] is not None, label="chrono dx"):
        shift(d, "DxDT", (d["_adm"]["_end"] + timedelta(days=rng.uniform(2, 10))) - get_dt(d, "DxDT"),
              "diagnosis after discharge")
    for p in choose(E["patient"], 4, lambda p: p["_admissions"] and get_dt(p, "BirthDate"), label="chrono dob"):
        first = min(get_dt(a, "AdmitDT") for a in p["_admissions"])
        shift(p, "BirthDate", (first.date() + timedelta(days=rng.randint(30, 400))) - get_dt(p, "BirthDate"),
              "birth date after first admission")

    # ---- status / discharge mismatch ------------------------------------------
    for a in choose(E["admission"], 5, lambda a: a["_discharge"] and not a["_died"], label="status1"):
        log_defect(a, "Status", "status_discharge_mismatch",
                   f"{a['Status']!r} -> 'Admitted' although a discharge record exists")
        a["Status"] = "Admitted"
    for a in choose(E["admission"], 5, lambda a: a["_discharge"] and not a["_died"]
                    and all(is_free(r) for r in subtree(a)), lock_subtree=True, label="status2"):
        log_defect(a, "Discharge", "status_discharge_mismatch",
                   f"Status {a['Status']!r} but discharge record {a['_discharge'][0]['@dischargeNo']} removed")
        a["_discharge"] = []

    # ---- missing primary diagnosis -----------------------------------------
    for a in choose(E["admission"], 15, lambda a: a["_discharge"] and all(is_free(d) for d in a["_dx"]),
                    label="missing_primary"):
        for d in a["_dx"]:
            if d["_primary"]:
                log_defect(a, "Dx/@kind", "missing_primary_diagnosis",
                           f"primary diagnosis {d['@dxNo']} relabelled {d['@kind']!r} -> 'Additional'")
                d["@kind"] = "Additional"
                mark(d)

    E = flatten(world)

    # ---- dates: ambiguous, other formats, invalid, time zones -----------------
    DT_FIELDS = [("dx", "DxDT"), ("triage", "AssessedDT"), ("stay", "InDT"), ("imaging", "PerformedDT"),
                 ("note", "WrittenDT"), ("order", "RequestedDT"), ("proc", "ProcDT"), ("admission", "AdmitDT")]

    def date_targets(n, cond):
        out = []
        for _ in range(n):
            ent, field = rng.choice(DT_FIELDS)
            got = choose(E[ent], 1, lambda r: get_dt(r, field) is not None and cond(get_dt(r, field)),
                         label=f"date {field}")
            out += [(r, field) for r in got]
        return out

    for r, f in date_targets(17, lambda d: d.day <= 12 and d.day != d.month):
        old = r[f]
        r[f] = get_dt(r, f).strftime("%d/%m/%Y %H:%M")
        log_defect(r, f, "ambiguous_date", f"{old} written as {r[f]} (day/month order unclear)")
    for p in choose(E["patient"], 3, lambda p: get_dt(p, "BirthDate") and get_dt(p, "BirthDate").day <= 12
                    and get_dt(p, "BirthDate").day != get_dt(p, "BirthDate").month, label="ambig dob"):
        old = p["BirthDate"]
        p["BirthDate"] = get_dt(p, "BirthDate").strftime("%d/%m/%Y")
        log_defect(p, "BirthDate", "ambiguous_date", f"{old} written as {p['BirthDate']} (day/month order unclear)")
    for r, f in date_targets(15, lambda d: d.day > 12):
        old = r[f]
        r[f] = get_dt(r, f).strftime(rng.choice(["%d %b %Y %H:%M", "%Y-%m-%dT%H:%M", "%d/%m/%Y %H:%M"]))
        log_defect(r, f, "date_format_variant", f"{old} written as {r[f]} (other format, unambiguous)")
    for r, f in date_targets(10, lambda d: True):
        d = get_dt(r, f)
        old = r[f]
        r[f] = rng.choice([f"{d.year}/02/30 {d:%H:%M}", f"{d.year}/13/{d.day:02d} {d:%H:%M}",
                           "0000/00/00 00:00", f"{d:%Y/%m/%d} 25:{d.minute:02d}"])
        log_defect(r, f, "invalid_date", f"{old} -> {r[f]} (impossible date/time)")
    for r, f in date_targets(10, lambda d: True):
        d = get_dt(r, f)
        utc = d - timedelta(hours=2)
        old = r[f]
        r[f] = rng.choice([f"{utc:%Y/%m/%d %H:%M}Z", f"{utc:%Y/%m/%d %H:%M} +00:00", f"{utc:%Y/%m/%d %H:%M} UTC"])
        log_defect(r, f, "timezone_utc", f"{old} SAST written in UTC as {r[f]}")

    # ---- invalid numbers and wrong units (triage) --------------------------
    BAD_NUM = [("Pulse", ["999", "0", "abc", "1200"]), ("SpO2", ["104", "-5", "150"]),
               ("Pain", ["12", "-1", "ten", "15"]), ("RespRate", ["300", "0"]),
               ("TempC", ["3.7", "373", "0.0"]), ("BP", ["120/", "1200/80", "80/120/60"])]
    for t in choose(E["triage"], 30, label="invalid_numeric"):
        field, opts = rng.choice(BAD_NUM)
        old = t[field]
        t[field] = rng.choice(opts)
        log_defect(t, field, "invalid_numeric", f"{old} -> {t[field]}")
    for t in choose(E["triage"], 20, label="unit"):
        c = float(t["TempC"])
        old = t["TempC"]
        if rng.random() < 0.7:
            t["TempC"] = f"{c * 9 / 5 + 32:.1f}"
            log_defect(t, "TempC", "wrong_unit", f"{old} C recorded in Fahrenheit as {t['TempC']}")
        else:
            t["TempC"] = rng.choice([f"{c:.1f} C", f"{c:.1f}°C", f"{c:.1f}degC"])
            log_defect(t, "TempC", "unit_in_value", f"{old} written with unit text as {t['TempC']!r}")

    # ---- ICD-9 formatting and codes outside the dictionary --------------------
    for d in choose(E["dx"], 8, lambda d: d["Code"] and d["Code"].startswith("0"), label="icd leading 0"):
        old = d["Code"]
        d["Code"] = old.lstrip("0")
        log_defect(d, "Code", "icd9_format", f"{old} -> {d['Code']} (leading zero lost)")
    for d in choose(E["dx"], 12, lambda d: d["Code"] and "." in d["Code"], label="icd dotless"):
        old = d["Code"]
        d["Code"] = old.replace(".", "")
        log_defect(d, "Code", "icd9_format", f"{old} -> {d['Code']} (dot missing)")
    for d in choose(E["dx"], 10, lambda d: d["Code"], label="icd spacing"):
        old = d["Code"]
        d["Code"] = old.lower() if old[0] in "VE" else rng.choice([f" {old} ", f"{old} ", f"ICD9:{old}"])
        if d["Code"] == old:
            d["Code"] = f" {old}"
        log_defect(d, "Code", "icd9_format", f"{old!r} -> {d['Code']!r}")
    fake = [c for c in ["486.0", "999.99", "123.45", "042.1", "411.9", "777.7", "250.9", "428.7"]
            if not dx_in_cms(c)]
    for d in choose(E["dx"], 15, lambda d: d["Code"], label="icd not in dict"):
        old = d["Code"]
        d["Code"] = rng.choice(fake)
        log_defect(d, "Code", "icd9_not_in_dictionary", f"{old} -> {d['Code']} (not a valid ICD-9-CM code)")

    # ---- capitalization / whitespace --------------------------------------
    TEXT = [("admission", "Category", 25), ("stay", "Unit", 25), ("triage", "SATS", 20),
            ("discharge", "Destination", 12), ("admission", "Status", 10), ("dx", "@kind", 10),
            ("patient", "Sex", 10), ("patient", "Name/Given", 10), ("patient", "Name/Surname", 10),
            ("note", "Type", 8), ("imaging", "Modality", 5), ("order", "@priority", 5)]
    for ent, field, n in TEXT:
        for r in choose(E[ent], n, lambda r: isinstance(r.get(field), str) and r[field].strip(),
                        label=f"text {field}"):
            old = r[field]
            r[field] = mess_text(old)
            log_defect(r, field, "text_format", f"{old!r} -> {r[field]!r}")

    # ---- missing optional values -------------------------------------------
    OPTIONAL = [("patient", "Contact/Address", 6), ("patient", "Contact/Cell", 6),
                ("patient", "NextOfKin/@cell", 4), ("admission", "MedicalAid", 6),
                ("admission", "Complaint", 4), ("triage", "Allergies", 5), ("triage", "CurrentMeds", 4),
                ("triage", "Pulse", 3), ("stay", "Ward", 4), ("stay", "Bed", 4),
                ("imaging", "Report", 4), ("discharge", "FollowUp", 4), ("order", "Reason", 3),
                ("note", "Text", 3)]
    for ent, field, n in OPTIONAL:
        for r in choose(E[ent], n, lambda r: r.get(field), label=f"optional {field}"):
            old = r[field]
            r[field] = placeholder()
            log_defect(r, field, "missing_optional", f"{show(old)} -> {show(r[field])}")

    # ---- exact duplicates (copies of untouched records) ---------------------
    for p in choose(E["patient"], 4, lambda p: not p["_admissions"], label="dup patient"):
        world["patients"].insert(world["patients"].index(p) + 1, clone(p))
        log_defect(p, "(whole record)", "exact_duplicate", "patient record repeated")
    for a in choose(E["admission"], 6, lambda a: all(is_free(r) for r in subtree(a)), lock_subtree=True,
                    label="dup admission"):
        lst = a["_pat"]["_admissions"]
        lst.insert(lst.index(a) + 1, clone(a))
        for r in subtree(a):
            log_defect(r, "(whole record)", "exact_duplicate",
                       "admission repeated with all nested records" if r is a
                       else f"repeated as part of duplicated admission {a['@admissionNo']}")
    for d in choose(E["dx"], 8, label="dup dx"):
        lst = d["_adm"]["_dx"]
        lst.insert(lst.index(d) + 1, clone(d))
        log_defect(d, "(whole record)", "exact_duplicate", "diagnosis repeated")
    for n in choose(E["note"], 5, label="dup note"):
        world["notes"].insert(world["notes"].index(n) + 1, clone(n))
        log_defect(n, "(whole record)", "exact_duplicate", "note repeated")


# =============================================================================
# STEP 3 - WRITE XML
# =============================================================================
SPEC = {
    "staff": ("Member", ["@staffNo", "Name/Given", "Name/Surname", "Role", "Department"]),
    "patient": ("Patient", ["@patientNo", "Name/Given", "Name/Surname", "BirthDate", "Sex", "Contact/Address",
                            "Contact/Cell", "NextOfKin/@name", "NextOfKin/@cell", "VitalStatus"]),
    "admission": ("Admission", ["@admissionNo", "@ref", "AdmitDT", "Category", "ArrivedVia", "Complaint",
                                "MedicalAid", "Status"]),
    "triage": ("Triage", ["@triageNo", "@nurse", "AssessedDT", "BP", "Pulse", "RespRate", "TempC", "SpO2",
                          "Pain", "Symptoms", "Allergies", "CurrentMeds", "SATS"]),
    "stay": ("Stay", ["@stayNo", "@doctor", "Unit", "Ward", "Room", "Bed", "InDT", "OutDT", "TransferReason"]),
    "dx": ("Dx", ["@dxNo", "@doctor", "@kind", "Code", "DxDT"]),
    "order": ("Request", ["@requestNo", "@doctor", "@priority", "RequestedDT", "Reason", "Status"]),
    "imaging": ("Imaging", ["@imagingNo", "@radiographer", "Modality", "BodyPart", "PerformedDT", "Status",
                            "ImageRef", "Report"]),
    "proc": ("Procedure", ["@procNo", "@surgeon", "ProcCode", "ProcName", "ProcDT"]),
    "discharge": ("Discharge", ["@dischargeNo", "@doctor", "DischargeDT", "Destination", "Condition",
                                "Medication", "FollowUp", "Appointments"]),
    "note": ("Note", ["@noteNo", "@admission", "@author", "Type", "WrittenDT", "Text", "PlannedInvestigations"]),
}
CONTAINERS = [("_triage", None), ("_stays", "WardStays"), ("_dx", "Diagnoses"),
              ("_orders", "Investigations"), ("_procs", "Theatre"), ("_discharge", None)]


def to_xml(parent, rec):
    tag, keys = SPEC[rec["_entity"]]
    el = ET.SubElement(parent, tag)
    for key in keys:
        val = rec.get(key)
        if val is None:
            continue
        node, parts = el, key.split("/")
        for part in parts[:-1]:
            child = node.find(part)
            node = child if child is not None else ET.SubElement(node, part)
        if parts[-1].startswith("@"):
            node.set(parts[-1][1:], val)
        else:
            ET.SubElement(node, parts[-1]).text = val
    return el


def write_xml(root, path):
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)


def write_files(world):
    RAW_DIR.mkdir(exist_ok=True)
    meta = {"system": SOURCE_SYSTEM, "facility": FACILITY, "exportedAt": EXPORT_DT.strftime(DT_FMT),
            "localTime": "SAST (UTC+02:00)"}

    root = ET.Element("StaffList", meta)
    for s in world["staff"]:
        to_xml(root, s)
    write_xml(root, RAW_DIR / "staff.xml")

    root = ET.Element("HospitalRecords", meta)
    for p in world["patients"]:
        pel = to_xml(root, p)
        if p["_admissions"]:
            adms = ET.SubElement(pel, "Admissions")
            for a in p["_admissions"]:
                ael = to_xml(adms, a)
                for key, ctag in CONTAINERS:
                    if not a[key]:
                        continue
                    holder = ET.SubElement(ael, ctag) if ctag else ael
                    for c in a[key]:
                        cel = to_xml(holder, c)
                        for im in c.get("_imaging", []):
                            to_xml(cel, im)
    write_xml(root, RAW_DIR / "hospital_records.xml")

    root = ET.Element("ClinicalNotes", meta)
    for n in world["notes"]:
        to_xml(root, n)
    write_xml(root, RAW_DIR / "clinical_notes.xml")

    with open(RAW_DIR / "planted_defects.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["file", "entity", "record_id", "field", "defect_type", "description"])
        w.writeheader()
        w.writerows(planted)


# =============================================================================
# MAIN
# =============================================================================


def main():
    used_codes = {c for sc in SCENARIOS + [NEWBORN] for c in sc["primary"] + sc["secondary"]}
    missing = sorted(c for c in used_codes if not dx_in_cms(c))
    if missing:
        sys.exit(f"ICD-9 codes not found in the CMS file: {missing}")

    world = build_world()
    assign_ids(world)
    coverage = query_coverage(world)
    inject(world)
    write_files(world)

    E = flatten(world)
    order = ["staff", "patient", "admission", "triage", "stay", "dx", "order", "imaging", "proc",
             "discharge", "note"]
    print(f"Raw records written to {RAW_DIR}")
    print(f"  {'entity':<12}{'records':>8}")
    for ent in order:
        print(f"  {ent:<12}{len(E[ent]):>8}")
    print(f"  {'TOTAL':<12}{sum(len(E[e]) for e in order):>8}")
    print(f"\nICD-9 codes used: {len(used_codes)} (all verified against CMS v32)")
    print(f"\nPlanted defects: {len(planted)}")
    counts = {}
    for d in planted:
        counts[d["defect_type"]] = counts.get(d["defect_type"], 0) + 1
    for k, v in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {k:<30}{v:>5}")
    print("\nPhase 1 query coverage (clean data, before defects):")
    for k, v in coverage.items():
        print(f"  {k:<42}{v:>5}")


if __name__ == "__main__":
    main()
