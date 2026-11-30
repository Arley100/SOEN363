#!/usr/bin/env python
"""
Task 2: CSV Cleaning Pipeline – SOEN363 Project Phase 2

Usage (from source_csv_raw/):
    python cleaner.py

Outputs in out/clean/:
  patients.csv, admissions.csv, triage.csv, unit_stays.csv,
  diagnoses.csv, discharges.csv, staff.csv
  quarantine.csv, cleaning_log.csv, cleaning_summary.json,
  entity_id_map.csv, review_patients.csv

Design decisions are documented inline where the spec requires them.
"""

import csv
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# ═══════════════════════════════════════════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════════════════════════════════════════
SOURCE_SYSTEM = "CityHospitalEHR"
CONTINENT = "North America"

RAW_DIR = Path("raw")
CLEAN_DIR = Path("out/clean")
VALID_ICD9 = {
    "038.9",   # Septicemia, unspecified
    "250.00",  # Diabetes mellitus, type II, uncomplicated
    "272.4",   # Hyperlipidemia, NEC
    "276.51",  # Dehydration
    "401.9",   # Essential hypertension, unspecified
    "410.90",  # Acute MI, unspecified site, initial episode
    "414.01",  # CAD, native coronary artery, without angina
    "427.31",  # Atrial fibrillation
    "428.0",   # Congestive heart failure, unspecified
    "486",     # Pneumonia, organism unspecified
    "491.21",  # COPD with acute exacerbation
    "518.81",  # Acute respiratory failure
    "585.9",   # Chronic kidney disease, unspecified
    "599.0",   # Urinary tract infection, unspecified
    "715.96",  # Osteoarthritis, unspecified, lower leg
    "724.2",   # Lumbago
    "780.60",  # Fever
    "789.00",  # Abdominal pain, unspecified site
    "820.8",   # Transcervical fracture of femur, unspecified
}

ADM_CATEGORY_MAP = {
    "er":           "ER",
    "urgent care":  "Urgent Care",
    "planned":      "Planned",
    "day case":     "Day Case",
}

ADM_STATE_MAP = {
    "discharged": "Discharged",
    "open":       "Open",
    "died":       "Died",
}

UNIT_MAP = {
    "ward":           "Ward",
    "emergency dept": "Emergency Dept",
    "icu":            "ICU",
    "ccu":            "CCU",
    "micu":           "MICU",
    "sicu":           "SICU",
}

PRIORITY_MAP = {
    "green":  "GREEN",
    "yellow": "YELLOW",
    "orange": "ORANGE",
    "red":    "RED",
}

DX_KIND_MAP = {
    "principal": "Principal",
    "secondary": "Secondary",
}

DESTINATION_MAP = {
    "home":     "Home",
    "transfer": "Transfer",
    "rehab":    "Rehab",
    "deceased": "Deceased",
}

SEX_MAP = {"m": "M", "f": "F"}
LIFE_FLAG_MAP = {"alive": "ALIVE", "deceased": "DECEASED"}
VITAL_RANGES = {
    "pulse":     (int,    20,  250),
    "resp_rate": (int,     4,   60),
    "spo2":      (int,    50,  100),
    "pain_0_10": (int,     0,   10),
    "temp_f":    (float,  90,  108),
}

_quarantine_rows: list = []
_log_rows: list = []
_summary: dict = defaultdict(lambda: defaultdict(int))

_DOUBLE_SPACE = re.compile(r" {2,}")
_MISSING_VALS = {"", "n/a"}
_ICD9_FMT = re.compile(r"^(\d{3}|V\d{2}|E\d{3})(\.\d{1,2})?$")


# ─── helpers ────────────────────────────────────────────────────────────────

def _is_missing(v: str) -> bool:
    return v.strip().lower() in _MISSING_VALS


def _norm(s: str) -> str:
    """strip() + collapse internal double-spaces to one."""
    return _DOUBLE_SPACE.sub(" ", s.strip())


def _quarantine(table: str, row_id, rule: str, reason: str, raw_row: dict) -> None:
    _quarantine_rows.append({
        "table":  table,
        "row_id": str(row_id),
        "rule":   rule,
        "reason": reason,
        "raw":    json.dumps(raw_row, ensure_ascii=False),
    })
    _summary[table][rule] += 1


def _log(table: str, row_id, field: str, old, new, rule: str) -> None:
    _log_rows.append({
        "table":     table,
        "row_id":    str(row_id),
        "field":     field,
        "old_value": str(old) if old is not None else "",
        "new_value": str(new) if new is not None else "",
        "rule":      rule,
    })


def _add_meta(row: dict, source_id) -> dict:
    row["source_system"] = SOURCE_SYSTEM
    row["continent"] = CONTINENT
    row["source_id"] = str(source_id)
    return row


def _map(v: str, mapping: dict):

    key = _norm(v).lower()
    if key in mapping:
        canonical = mapping[key]
        return canonical, canonical != v
    return "__UNMAPPED__", False


# ─── date / datetime parsing ─────────────────────────────────────────────────

def _parse_date(raw: str, field: str, table: str, row_id):

    s = raw.strip()
    if not s or s.lower() == "n/a":
        return None, False

    if s == "00/00/0000":
        _log(table, row_id, field, s, "",
             "B – sentinel 00/00/0000 treated as null")
        return None, True

    parts = s.split("/")
    if len(parts) != 3:
        return None, True

    try:
        n1, n2 = int(parts[0]), int(parts[1])
    except ValueError:
        return None, True

    # Detect MM/DD/YYYY: n2 > 12 means n2 cannot be a month → n1 is month
    if n2 > 12:
        try:
            dt = datetime.strptime(
                f"{parts[1]}/{parts[0]}/{parts[2]}", "%d/%m/%Y")
            iso = dt.strftime("%Y-%m-%d")
            _log(table, row_id, field, s, iso,
                 "C – MM/DD/YYYY order confirmed (position-2 value >12); swapped to DD/MM/YYYY")
            return iso, False
        except ValueError:
            return None, True

    # Both parts ≤ 12 OR first part > 12: try DD/MM/YYYY
    try:
        dt = datetime.strptime(s, "%d/%m/%Y")
        iso = dt.strftime("%Y-%m-%d")
        note = ""
        if n1 <= 12:
            note = (" Both parts ≤12; assumed DD/MM/YYYY (source standard)."
                    " Manual review recommended for the 7 manifest-flagged rows"
                    " (cannot auto-detect without external reference).")
        _log(table, row_id, field, s, iso,
             "C – date standardised to ISO." + note)
        return iso, False
    except ValueError:
        return None, True


def _parse_datetime(raw: str, field: str, table: str, row_id):
    """
    Parse a datetime expected in DD/MM/YYYY HH:MM (optional trailing Z).

    Returns (iso_str_or_None, is_invalid_bool).
    """
    s = raw.strip()
    if not s or s.lower() == "n/a":
        return None, False

    # Strip Z/UTC timezone suffix
    has_tz = False
    if s.endswith("Z"):
        has_tz = True
        s = s[:-1].strip()
    elif s.upper().endswith("UTC"):
        has_tz = True
        s = s[:-3].strip()

    if s.startswith("00/00/0000"):
        _log(table, row_id, field, raw.strip(), "",
             "B – sentinel 00/00/0000 treated as null")
        return None, True

    # Try DD/MM/YYYY HH:MM
    try:
        dt = datetime.strptime(s, "%d/%m/%Y %H:%M")
        iso = dt.strftime("%Y-%m-%d %H:%M")
        if has_tz:
            _log(table, row_id, field, raw.strip(), iso,
                 "C – stripped Z/UTC suffix; timestamp treated as local time (EST)."
                 " Assumption: suffix was an erroneous data-entry artefact.")
        elif iso != raw.strip():
            _log(table, row_id, field, raw.strip(), iso,
                 "C – datetime standardised to ISO YYYY-MM-DD HH:MM")
        return iso, False
    except ValueError:
        pass

    # Try MM/DD/YYYY HH:MM (n2 > 12 test)
    parts = s.split("/")
    if len(parts) >= 2:
        try:
            n2 = int(parts[1])
        except (ValueError, IndexError):
            n2 = 0
        if n2 > 12:
            swapped = f"{parts[1]}/{parts[0]}/{'/'.join(parts[2:])}"
            try:
                dt = datetime.strptime(swapped, "%d/%m/%Y %H:%M")
                iso = dt.strftime("%Y-%m-%d %H:%M")
                _log(table, row_id, field, raw.strip(), iso,
                     "C – MM/DD/YYYY HH:MM order confirmed (position-2 >12); swapped")
                return iso, False
            except ValueError:
                pass

    return None, True


# ─── ICD-9 ──────────────────────────────────────────────────────────────────

def _fix_icd9(raw: str):
    """
    Strip whitespace and insert missing dot.

    Numeric codes:  3 digits → no change; 4 → xxx.y; 5 → xxx.yz
    V-codes:        V + 2 → no change; V + 3 → V##.#; V + 4 → V##.##
    E-codes:        E + 3 → no change; E + 4 → E###.#; E + 5 → E###.##

    Returns (fixed_code, was_changed, format_valid, in_dictionary).
    """
    code = raw.strip()
    if not code:
        return code, False, False, False

    orig = code
    if "." not in code:
        if code.isdigit():
            if len(code) == 4:
                code = f"{code[:3]}.{code[3:]}"
            elif len(code) == 5:
                code = f"{code[:3]}.{code[3:]}"
        elif code.startswith("V") and code[1:].isdigit():
            rest = code[1:]
            if len(rest) == 3:
                code = f"V{rest[:2]}.{rest[2:]}"
            elif len(rest) == 4:
                code = f"V{rest[:2]}.{rest[2:]}"
        elif code.startswith("E") and code[1:].isdigit():
            rest = code[1:]
            if len(rest) == 4:
                code = f"E{rest[:3]}.{rest[3:]}"
            elif len(rest) == 5:
                code = f"E{rest[:3]}.{rest[3:]}"

    was_changed = code != orig
    format_valid = bool(_ICD9_FMT.fullmatch(code))
    in_dict = code in VALID_ICD9
    return code, was_changed, format_valid, in_dict


# ─── CSV I/O ─────────────────────────────────────────────────────────────────

def _load(path: Path) -> list:
    with open(path, encoding="utf-8", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def _write(path: Path, fieldnames: list, rows: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


# ─── patients ────────────────────────────────────────────────────────────────

def clean_patients(raw: list):
    """
    Returns (clean_rows, entity_id_map, review_rows).

    entity_id_map : {original pat_no → surviving pat_no}
    review_rows   : same-normalised-name, different birth_date pairs
    """
    TABLE = "patients"
    PK = "pat_no"

    seen_hash = {}   # tuple(all_values) → first row index
    exact_dupe_idxs = set()  # indices of duplicate rows (second, third …)
    for idx, row in enumerate(raw):
        t = tuple(row.values())
        if t in seen_hash:
            _quarantine(TABLE, row[PK], "exact_duplicate",
                        f"Identical row already seen; first occurrence at index {seen_hash[t]}", row)
            exact_dupe_idxs.add(idx)
        else:
            seen_hash[t] = idx

    _today_iso = datetime.today().strftime("%Y-%m-%d")

    def _entity_key_for(row):
        """Return (norm_g, norm_f, iso_dob) or None if ineligible."""
        if _is_missing(row["sex"]) or _is_missing(row["birth_date"]):
            return None
        if _norm(row["sex"]).lower() not in SEX_MAP:
            return None
        if _norm(row["life_flag"]).lower() not in LIFE_FLAG_MAP:
            return None
        s = row["birth_date"].strip()
        if not s or s.lower() == "n/a" or s == "00/00/0000":
            return None
        parts = s.split("/")
        if len(parts) != 3:
            return None
        try:
            n1, n2, n3 = int(parts[0]), int(parts[1]), int(parts[2])
        except ValueError:
            return None
        if n2 > 12:
            n1, n2 = n2, n1   # MM/DD → DD/MM
        try:
            iso_dob = f"{n3:04d}-{n2:02d}-{n1:02d}"
            datetime.strptime(iso_dob, "%Y-%m-%d")  # validates e.g. 31/02
        except ValueError:
            return None
        if iso_dob > _today_iso:
            return None
        return (_norm(row["given_name"]).lower(),
                _norm(row["family_name"]).lower(),
                iso_dob)

    _ent_survivor: dict = {}   # entity_key → lowest int(pat_no) str
    for idx, row in enumerate(raw):
        if idx in exact_dupe_idxs:
            continue
        pk = row[PK]
        ekey = _entity_key_for(row)
        if ekey is None:
            continue
        existing = _ent_survivor.get(ekey)
        if existing is None or int(pk) < int(existing):
            _ent_survivor[ekey] = pk

    # entity_non_survivors: {pat_no → surviving_pat_no} for rows that lose
    entity_non_survivors: dict = {}
    for idx, row in enumerate(raw):
        if idx in exact_dupe_idxs:
            continue
        pk = row[PK]
        ekey = _entity_key_for(row)
        if ekey is None:
            continue
        survivor = _ent_survivor[ekey]
        if survivor != pk:
            entity_non_survivors[pk] = survivor

    # ── Clean unique rows ────────────────────────────────────────────────
    clean = []
    entity_id_map = {}   # original pat_no → surviving pat_no

    for idx, row in enumerate(raw):
        pk = row[PK]
        if idx in exact_dupe_idxs:
            # Map duplicate to the surviving first occurrence
            first_idx = seen_hash[tuple(row.values())]
            entity_id_map[pk] = raw[first_idx][PK]
            continue

        r = dict(row)   # working copy (raw stays unchanged for quarantine log)

        # ── A. Text normalisation ───────────────────────────────────────
        for col in ("given_name", "family_name", "addr", "kin_name"):
            old = r[col]
            new = _norm(old)
            if new != old:
                _log(TABLE, pk, col, old, new, "A – strip / collapse whitespace")
                r[col] = new

        # Fix first-character capitalisation if starts lowercase
        for col in ("given_name", "family_name", "kin_name"):
            if r[col] and r[col][0].islower():
                old = r[col]
                r[col] = r[col][0].upper() + r[col][1:]
                _log(TABLE, pk, col, old, r[col],
                     "A – capitalise first letter (source had lowercase first char)")

        # ── B. Missing optional: phone ──────────────────────────────────
        if _is_missing(r["phone"]):
            if r["phone"].strip():
                _log(TABLE, pk, "phone", r["phone"],
                     "", "B – N/A → null (optional field)")
            r["phone"] = ""

        # ── A/B. sex ────────────────────────────────────────────────────
        if _is_missing(r["sex"]):
            if r["sex"].strip():
                _log(TABLE, pk, "sex", r["sex"], "", "B – N/A → null")
            r["sex"] = ""
            _quarantine(TABLE, pk, "missing_required",
                        "sex is required; N/A treated as null", row)
            entity_id_map[pk] = pk
            continue

        canonical_sex, changed = _map(r["sex"], SEX_MAP)
        if canonical_sex == "__UNMAPPED__":
            _quarantine(TABLE, pk, "unmapped_category",
                        f"sex={repr(r['sex'])} not in canonical set {{M, F}}", row)
            entity_id_map[pk] = pk
            continue
        if changed:
            _log(TABLE, pk, "sex", r["sex"],
                 canonical_sex, "A – category normalised")
        r["sex"] = canonical_sex

        # ── B. birth_date required ──────────────────────────────────────
        if _is_missing(r["birth_date"]):
            if r["birth_date"].strip():
                _log(TABLE, pk, "birth_date",
                     r["birth_date"], "", "B – N/A → null")
            r["birth_date"] = ""
            _quarantine(TABLE, pk, "missing_required",
                        "birth_date is required", row)
            entity_id_map[pk] = pk
            continue

        # ── C. Parse / standardise birth_date ──────────────────────────
        iso, invalid = _parse_date(r["birth_date"], "birth_date", TABLE, pk)
        if invalid or iso is None:
            _quarantine(TABLE, pk, "invalid_date",
                        f"birth_date={repr(r['birth_date'])} is impossible or unrecognisable", row)
            entity_id_map[pk] = pk
            continue
        # C. Future birth_date check: a birth_date after today is impossible
        if iso > datetime.today().strftime("%Y-%m-%d"):
            _quarantine(TABLE, pk, "invalid_date",
                        f"birth_date={iso} is a future date (after today); impossible", row)
            entity_id_map[pk] = pk
            continue
        r["birth_date"] = iso

        # ── A. life_flag ────────────────────────────────────────────────
        canonical_lf, changed = _map(r["life_flag"], LIFE_FLAG_MAP)
        if canonical_lf == "__UNMAPPED__":
            _quarantine(TABLE, pk, "unmapped_category",
                        f"life_flag={repr(r['life_flag'])} not in canonical set {{ALIVE, DECEASED}}", row)
            entity_id_map[pk] = pk
            continue
        if changed:
            _log(TABLE, pk, "life_flag", r["life_flag"], canonical_lf,
                 "A – category normalised")
        r["life_flag"] = canonical_lf

        if pk in entity_non_survivors:
            surviving = entity_non_survivors[pk]
            _quarantine(TABLE, pk, "duplicate_entity",
                        f"Same normalised name and birth_date as pat_no {surviving}; "
                        "this row is the duplicate", row)
            entity_id_map[pk] = surviving
            continue
        else:
            entity_id_map[pk] = pk

        _add_meta(r, pk)
        clean.append(r)
        _summary[TABLE]["clean"] += 1

    exact_dupe_pk_set = {raw[i][PK] for i in exact_dupe_idxs}

    name_to_pks: dict = defaultdict(list)
    for row in raw:
        if row[PK] in exact_dupe_pk_set:
            continue
        key = (_norm(row["given_name"]).lower(),
               _norm(row["family_name"]).lower())
        name_to_pks[key].append(row[PK])

    review = []
    for key, pks in name_to_pks.items():
        if len(pks) < 2:
            continue
        pks_sorted = sorted(pks, key=int)
        dobs = {pk: next(r["birth_date"]
                         for r in raw if r[PK] == pk) for pk in pks_sorted}
        if len(set(dobs.values())) > 1:
            others = {pk: dobs[pk] for pk in pks_sorted}
            for pk in pks_sorted:
                for rw in raw:
                    if rw[PK] == pk:
                        review.append({
                            **rw,
                            "note": (f"Same normalised name as "
                                     f"{[p for p in pks_sorted if p != pk]}; "
                                     f"DOBs differ {others}; kept as separate patients"),
                        })
                        break

    return clean, entity_id_map, review


# ─── admissions ──────────────────────────────────────────────────────────────

def clean_admissions(raw: list, raw_pat_pks: set, clean_pat_pks: set):
    """
    Returns (clean_rows, quarantined_adm_nos).
    raw_pat_pks  : all pat_nos that exist in the raw patients file.
    clean_pat_pks: pat_nos that survived cleaning.
    """
    TABLE = "admissions"
    PK = "adm_no"

    seen_hash = {}   # tuple(all_values) → first row index
    exact_dupe_idxs = set()
    for idx, row in enumerate(raw):
        t = tuple(row.values())
        if t in seen_hash:
            _quarantine(TABLE, row[PK], "exact_duplicate",
                        f"Identical row already seen; first occurrence at index {seen_hash[t]}", row)
            exact_dupe_idxs.add(idx)
        else:
            seen_hash[t] = idx

    clean = []
    quarantined_adm_nos = set()

    for idx, row in enumerate(raw):
        pk = row[PK]
        if idx in exact_dupe_idxs:
            quarantined_adm_nos.add(pk)
            continue

        r = dict(row)

        if r["pat_no"] not in raw_pat_pks:
            _quarantine(TABLE, pk, "broken_reference",
                        f"pat_no={r['pat_no']} does not exist in patients.csv", row)
            quarantined_adm_nos.add(pk)
            continue
        if r["pat_no"] not in clean_pat_pks:
            _quarantine(TABLE, pk, "cascade_parent_quarantined",
                        f"pat_no={r['pat_no']} exists in patients.csv but was quarantined", row)
            quarantined_adm_nos.add(pk)
            continue

        # ── A. adm_category ─────────────────────────────────────────────
        if not _is_missing(r["adm_category"]):
            canonical, changed = _map(r["adm_category"], ADM_CATEGORY_MAP)
            if canonical == "__UNMAPPED__":
                _quarantine(TABLE, pk, "unmapped_category",
                            f"adm_category={repr(r['adm_category'])} not mappable", row)
                quarantined_adm_nos.add(pk)
                continue
            if changed:
                _log(TABLE, pk, "adm_category", r["adm_category"], canonical,
                     "A – category normalised (strip / case)")
            r["adm_category"] = canonical

        # ── A. adm_state ────────────────────────────────────────────────
        if not _is_missing(r["adm_state"]):
            canonical, changed = _map(r["adm_state"], ADM_STATE_MAP)
            if canonical == "__UNMAPPED__":
                _quarantine(TABLE, pk, "unmapped_category",
                            f"adm_state={repr(r['adm_state'])} not mappable", row)
                quarantined_adm_nos.add(pk)
                continue
            if changed:
                _log(TABLE, pk, "adm_state", r["adm_state"], canonical,
                     "A – category normalised")
            r["adm_state"] = canonical

        # ── B. adm_ts required ──────────────────────────────────────────
        if _is_missing(r["adm_ts"]):
            if r["adm_ts"].strip():
                _log(TABLE, pk, "adm_ts", r["adm_ts"], "", "B – N/A → null")
            r["adm_ts"] = ""
            _quarantine(TABLE, pk, "missing_required",
                        "adm_ts is required; value missing or N/A", row)
            quarantined_adm_nos.add(pk)
            continue

        # ── C. Parse adm_ts ─────────────────────────────────────────────
        iso, invalid = _parse_datetime(r["adm_ts"], "adm_ts", TABLE, pk)
        if invalid or iso is None:
            _quarantine(TABLE, pk, "invalid_date",
                        f"adm_ts={repr(r['adm_ts'])} is invalid or impossible", row)
            quarantined_adm_nos.add(pk)
            continue
        r["adm_ts"] = iso

        _add_meta(r, pk)
        clean.append(r)
        _summary[TABLE]["clean"] += 1

    return clean, quarantined_adm_nos


# ─── triage ──────────────────────────────────────────────────────────────────

def clean_triage(raw: list, raw_adm_pks: set, clean_adm: dict, quarantined_adm_nos: set):
    """
    raw_adm_pks       : all adm_nos in the raw admissions file.
    clean_adm         : {adm_no → clean admission row}
    quarantined_adm_nos : adm_nos that were quarantined.
    Returns clean_rows.
    """
    TABLE = "triage"
    PK = "triage_no"

    clean = []

    for row in raw:
        pk = row[PK]
        r = dict(row)

        # ── G. Reference / cascade for adm_no ──────────────────────────
        adm_no = r["adm_no"]
        if adm_no not in raw_adm_pks:
            _quarantine(TABLE, pk, "broken_reference",
                        f"adm_no={adm_no} does not exist in admissions.csv", row)
            continue
        if adm_no in quarantined_adm_nos or adm_no not in clean_adm:
            _quarantine(TABLE, pk, "cascade_parent_quarantined",
                        f"adm_no={adm_no} exists in admissions.csv but was quarantined", row)
            continue

        adm_row = clean_adm[adm_no]
        adm_ts = adm_row["adm_ts"]  # already ISO

        # ── A. priority ─────────────────────────────────────────────────
        if _is_missing(r["priority"]):
            if r["priority"].strip():
                _log(TABLE, pk, "priority",
                     r["priority"], "", "B – N/A → null")
            r["priority"] = ""
            _quarantine(TABLE, pk, "missing_required",
                        "priority is required; value is N/A or empty", row)
            continue

        canonical_p, changed = _map(r["priority"], PRIORITY_MAP)
        if canonical_p == "__UNMAPPED__":
            _quarantine(TABLE, pk, "unmapped_category",
                        f"priority={repr(r['priority'])} not in canonical set", row)
            continue
        if changed:
            _log(TABLE, pk, "priority", r["priority"], canonical_p,
                 "A – category normalised")
        r["priority"] = canonical_p

        # ── C. triage_ts ────────────────────────────────────────────────
        iso, invalid = _parse_datetime(r["triage_ts"], "triage_ts", TABLE, pk)
        if invalid or iso is None:
            _quarantine(TABLE, pk, "invalid_date",
                        f"triage_ts={repr(r['triage_ts'])} is invalid", row)
            continue
        r["triage_ts"] = iso

        # ── G. Chronology: triage_ts >= adm_ts ─────────────────────────
        if r["triage_ts"] < adm_ts:
            _quarantine(TABLE, pk, "chronology_error",
                        f"triage_ts={r['triage_ts']} is before adm_ts={adm_ts} "
                        f"for adm_no={adm_no}", row)
            continue

        if _is_missing(r["current_meds"]):
            if r["current_meds"].strip():
                _log(TABLE, pk, "current_meds", r["current_meds"], "",
                     "B – N/A → null (optional field)")
            r["current_meds"] = ""

        temp_f_raw = r.get("temp_f", "")
        temp_f_val = None
        temp_f_ok = False

        for col, (cast, lo, hi) in VITAL_RANGES.items():
            val_str = r.get(col, "")
            if _is_missing(val_str):
                r[col] = ""
                continue
            try:
                val = cast(val_str)
            except (ValueError, TypeError):
                r[col] = ""
                _log(TABLE, pk, col, val_str, "",
                     "D – non-numeric value; nulled")
                continue

            if val < lo or val > hi:
                _log(TABLE, pk, col, val_str, "",
                     f"D – {val} outside valid range [{lo}, {hi}]; nulled")
                # Use FIELD_ prefix: field-level counter excluded from row reconciliation
                _summary[TABLE]["FIELD_out_of_range_nulled"] += 1
                if col == "temp_f":
                    r["temp_f"] = ""
                else:
                    r[col] = ""
            else:
                r[col] = str(val)
                if col == "temp_f":
                    temp_f_val = val
                    temp_f_ok = True

        if temp_f_ok and temp_f_val is not None:
            temp_c = round((temp_f_val - 32) * 5 / 9, 1)
            _log(TABLE, pk, "temp_c",
                 f"{temp_f_val}°F", f"{temp_c}°C",
                 "D – converted °F to °C (formula: (F-32)×5/9); "
                 "original °F preserved here in log")
            r["temp_c"] = str(temp_c)
        else:
            r["temp_c"] = ""

        r.pop("temp_f", None)

        _add_meta(r, pk)
        clean.append(r)
        _summary[TABLE]["clean"] += 1

    return clean


# ─── unit_stays ───────────────────────────────────────────────────────────────

def clean_unit_stays(raw: list, raw_adm_pks: set, clean_adm: dict, quarantined_adm_nos: set):
    TABLE = "unit_stays"
    PK = "stay_no"

    clean = []

    for row in raw:
        pk = row[PK]
        r = dict(row)

        # ── G. Reference / cascade for adm_no ──────────────────────────
        adm_no = r["adm_no"]
        if adm_no not in raw_adm_pks:
            _quarantine(TABLE, pk, "broken_reference",
                        f"adm_no={adm_no} does not exist in admissions.csv", row)
            continue
        if adm_no in quarantined_adm_nos or adm_no not in clean_adm:
            _quarantine(TABLE, pk, "cascade_parent_quarantined",
                        f"adm_no={adm_no} exists in admissions.csv but was quarantined", row)
            continue

        adm_row = clean_adm[adm_no]
        adm_ts = adm_row["adm_ts"]
        adm_state = adm_row["adm_state"]

        # ── A. unit ─────────────────────────────────────────────────────
        canonical_u, changed = _map(r["unit"], UNIT_MAP)
        if canonical_u == "__UNMAPPED__":
            _quarantine(TABLE, pk, "unmapped_category",
                        f"unit={repr(r['unit'])} not in canonical set", row)
            continue
        if changed:
            _log(TABLE, pk, "unit", r["unit"], canonical_u,
                 "A – category normalised (strip / case)")
        r["unit"] = canonical_u

        # ── C. in_ts ────────────────────────────────────────────────────
        iso_in, invalid_in = _parse_datetime(r["in_ts"], "in_ts", TABLE, pk)
        if invalid_in or iso_in is None:
            _quarantine(TABLE, pk, "invalid_date",
                        f"in_ts={repr(r['in_ts'])} is invalid", row)
            continue
        r["in_ts"] = iso_in

        # ── G. Chronology: in_ts >= adm_ts ──────────────────────────────
        if r["in_ts"] < adm_ts:
            _quarantine(TABLE, pk, "chronology_error",
                        f"in_ts={r['in_ts']} is before adm_ts={adm_ts}", row)
            continue

        if _is_missing(r["out_ts"]):
            if r["out_ts"].strip():   # was N/A
                _log(TABLE, pk, "out_ts", r["out_ts"], "",
                     "B – N/A → null")
            r["out_ts"] = ""
            if adm_state != "Open":
                _quarantine(TABLE, pk, "missing_required",
                            f"out_ts is empty but admission {adm_no} is closed "
                            f"(adm_state={adm_state})", row)
                continue
        else:
            iso_out, invalid_out = _parse_datetime(
                r["out_ts"], "out_ts", TABLE, pk)
            if invalid_out or iso_out is None:
                _quarantine(TABLE, pk, "invalid_date",
                            f"out_ts={repr(r['out_ts'])} is invalid", row)
                continue
            r["out_ts"] = iso_out

            # Chronology: out_ts > in_ts
            if r["out_ts"] <= r["in_ts"]:
                _quarantine(TABLE, pk, "chronology_error",
                            f"out_ts={r['out_ts']} is not after in_ts={r['in_ts']}", row)
                continue

        # ── B. move_reason optional ──────────────────────────────────────
        if _is_missing(r["move_reason"]):
            if r["move_reason"].strip():
                _log(TABLE, pk, "move_reason", r["move_reason"], "",
                     "B – N/A → null (optional field)")
            r["move_reason"] = ""

        _add_meta(r, pk)
        clean.append(r)
        _summary[TABLE]["clean"] += 1

    return clean


# ─── diagnoses ────────────────────────────────────────────────────────────────

def clean_diagnoses(raw: list, raw_adm_pks: set, clean_adm: dict, quarantined_adm_nos: set):
    TABLE = "diagnoses"
    PK = "dx_no"

    # First pass: collect valid diagnoses per adm_no (for primary-dx check)
    clean_first_pass = []
    quarantined_dx = set()

    for row in raw:
        pk = row[PK]
        r = dict(row)

        # ── G. Reference / cascade for adm_no ──────────────────────────
        adm_no = r["adm_no"]
        if adm_no not in raw_adm_pks:
            _quarantine(TABLE, pk, "broken_reference",
                        f"adm_no={adm_no} does not exist in admissions.csv", row)
            quarantined_dx.add(pk)
            continue
        if adm_no in quarantined_adm_nos or adm_no not in clean_adm:
            _quarantine(TABLE, pk, "cascade_parent_quarantined",
                        f"adm_no={adm_no} exists in admissions.csv but was quarantined", row)
            quarantined_dx.add(pk)
            continue

        adm_row = clean_adm[adm_no]
        adm_ts = adm_row["adm_ts"]

        # ── A. dx_kind ──────────────────────────────────────────────────
        canonical_dk, changed = _map(r["dx_kind"], DX_KIND_MAP)
        if canonical_dk == "__UNMAPPED__":
            _quarantine(TABLE, pk, "unmapped_category",
                        f"dx_kind={repr(r['dx_kind'])} not in canonical set", row)
            quarantined_dx.add(pk)
            continue
        if changed:
            _log(TABLE, pk, "dx_kind", r["dx_kind"], canonical_dk,
                 "A – category normalised")
        r["dx_kind"] = canonical_dk

        # ── C. dx_ts ────────────────────────────────────────────────────
        iso, invalid = _parse_datetime(r["dx_ts"], "dx_ts", TABLE, pk)
        if invalid or iso is None:
            _quarantine(TABLE, pk, "invalid_date",
                        f"dx_ts={repr(r['dx_ts'])} is invalid", row)
            quarantined_dx.add(pk)
            continue
        r["dx_ts"] = iso

        # ── G. Chronology: dx_ts >= adm_ts ─────────────────────────────
        if r["dx_ts"] < adm_ts:
            _quarantine(TABLE, pk, "chronology_error",
                        f"dx_ts={r['dx_ts']} is before adm_ts={adm_ts}", row)
            quarantined_dx.add(pk)
            continue

        # ── E. ICD-9 ────────────────────────────────────────────────────
        fixed, was_changed, fmt_valid, in_dict = _fix_icd9(r["icd9"])

        if not fmt_valid:
            _quarantine(TABLE, pk, "icd9_format_error",
                        f"icd9={repr(r['icd9'])} invalid format even after dot insertion", row)
            quarantined_dx.add(pk)
            continue

        if was_changed:
            _log(TABLE, pk, "icd9", r["icd9"], fixed,
                 "E – inserted missing dot in ICD-9 code")
        r["icd9"] = fixed

        if not in_dict:
            _quarantine(TABLE, pk, "code_outside_dictionary",
                        f"icd9={repr(fixed)} not in the team's reference code set. "
                        "Decision: 486.0 has no subcategory in ICD-9; "
                        "other unknown codes to be re-checked when full dictionary provided.", row)
            quarantined_dx.add(pk)
            continue

        clean_first_pass.append(r)

    adm_dx_map: dict = defaultdict(list)
    for r in clean_first_pass:
        adm_dx_map[r["adm_no"]].append(r)

    clean = []
    for r in clean_first_pass:
        adm_no = r["adm_no"]
        adm_state = clean_adm[adm_no]["adm_state"]
        if adm_state != "Open":
            has_principal = any(d["dx_kind"] == "Principal"
                                for d in adm_dx_map[adm_no])
            if not has_principal:
                _quarantine(TABLE, r[PK], "missing_primary_diagnosis",
                            f"adm_no={adm_no} is closed (adm_state={adm_state}) "
                            "but has no Principal diagnosis; "
                            "this Secondary-only row is quarantined.", dict(r))
                continue

        _add_meta(r, r[PK])
        clean.append(r)
        _summary[TABLE]["clean"] += 1

    return clean


# ─── discharges ───────────────────────────────────────────────────────────────

def clean_discharges(raw: list, raw_adm_pks: set, clean_adm: dict, quarantined_adm_nos: set):
    TABLE = "discharges"
    PK = "dis_no"

    clean = []

    for row in raw:
        pk = row[PK]
        r = dict(row)

        # ── G. Reference / cascade for adm_no ──────────────────────────
        adm_no = r["adm_no"]
        if adm_no not in raw_adm_pks:
            _quarantine(TABLE, pk, "broken_reference",
                        f"adm_no={adm_no} does not exist in admissions.csv", row)
            continue
        if adm_no in quarantined_adm_nos or adm_no not in clean_adm:
            _quarantine(TABLE, pk, "cascade_parent_quarantined",
                        f"adm_no={adm_no} exists in admissions.csv but was quarantined", row)
            continue

        adm_row = clean_adm[adm_no]
        adm_ts = adm_row["adm_ts"]
        adm_state = adm_row["adm_state"]

        # ── A. destination ──────────────────────────────────────────────
        if _is_missing(r["destination"]):
            if r["destination"].strip():
                _log(TABLE, pk, "destination", r["destination"], "",
                     "B – N/A → null")
            r["destination"] = ""
            _quarantine(TABLE, pk, "missing_required",
                        "destination is required; value is N/A or empty", row)
            continue

        canonical_dest, changed = _map(r["destination"], DESTINATION_MAP)
        if canonical_dest == "__UNMAPPED__":
            _quarantine(TABLE, pk, "unmapped_category",
                        f"destination={repr(r['destination'])} not in canonical set", row)
            continue
        if changed:
            _log(TABLE, pk, "destination", r["destination"], canonical_dest,
                 "A – category normalised")
        r["destination"] = canonical_dest

        # ── G. Status consistency: destination ↔ adm_state ──────────────
        # "Died" ↔ "Deceased". If they disagree, the discharge is unreliable.
        dest_is_deceased = (r["destination"] == "Deceased")
        adm_is_died = (adm_state == "Died")
        if dest_is_deceased != adm_is_died:
            _quarantine(TABLE, pk, "inconsistent_status",
                        f"destination={r['destination']} disagrees with "
                        f"adm_state={adm_state} for adm_no={adm_no}", row)
            continue

        # ── C. dis_ts ────────────────────────────────────────────────────
        iso, invalid = _parse_datetime(r["dis_ts"], "dis_ts", TABLE, pk)
        if invalid or iso is None:
            _quarantine(TABLE, pk, "invalid_date",
                        f"dis_ts={repr(r['dis_ts'])} is invalid", row)
            continue
        r["dis_ts"] = iso

        # ── G. Chronology: dis_ts >= adm_ts ─────────────────────────────
        if r["dis_ts"] < adm_ts:
            _quarantine(TABLE, pk, "chronology_error",
                        f"dis_ts={r['dis_ts']} is before adm_ts={adm_ts}", row)
            continue

        # ── B. Optional text fields ──────────────────────────────────────
        for col in ("discharge_meds", "instructions", "appointments",
                    "condition_text"):
            if _is_missing(r[col]):
                if r[col].strip():
                    _log(TABLE, pk, col, r[col], "",
                         "B – N/A → null (optional field)")
                r[col] = ""

        _add_meta(r, pk)
        clean.append(r)
        _summary[TABLE]["clean"] += 1

    return clean


# ─── staff ────────────────────────────────────────────────────────────────────

def clean_staff(raw: list):
    TABLE = "staff"
    PK = "staff_code"

    clean = []
    for row in raw:
        pk = row[PK]
        r = dict(row)

        for col in ("given_name", "family_name"):
            old = r[col]
            new = _norm(old)
            if new != old:
                _log(TABLE, pk, col, old, new, "A – strip / collapse whitespace")
                r[col] = new
            if r[col] and r[col][0].islower():
                old2 = r[col]
                r[col] = r[col][0].upper() + r[col][1:]
                _log(TABLE, pk, col, old2, r[col],
                     "A – capitalise first letter")

        _add_meta(r, pk)
        clean.append(r)
        _summary[TABLE]["clean"] += 1

    return clean


# ═══════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════

def main():
    # ── Load all raw tables ───────────────────────────────────────────────
    print("Loading raw tables …")
    raw_patients = _load(RAW_DIR / "patients.csv")
    raw_admissions = _load(RAW_DIR / "admissions.csv")
    raw_triage = _load(RAW_DIR / "triage.csv")
    raw_unit_stays = _load(RAW_DIR / "unit_stays.csv")
    raw_diagnoses = _load(RAW_DIR / "diagnoses.csv")
    raw_discharges = _load(RAW_DIR / "discharges.csv")
    raw_staff = _load(RAW_DIR / "staff.csv")

    raw_counts = {
        "patients":   len(raw_patients),
        "admissions": len(raw_admissions),
        "triage":     len(raw_triage),
        "unit_stays": len(raw_unit_stays),
        "diagnoses":  len(raw_diagnoses),
        "discharges": len(raw_discharges),
        "staff":      len(raw_staff),
    }

    # ── Build raw PK sets (for broken_reference vs cascade distinction) ──
    raw_pat_pks = {r["pat_no"] for r in raw_patients}
    raw_adm_pks = {r["adm_no"] for r in raw_admissions}

    # ── Clean in dependency order ─────────────────────────────────────────
    print("Cleaning patients …")
    clean_pat, entity_id_map, review_pat = clean_patients(raw_patients)
    clean_pat_pks = {r["pat_no"] for r in clean_pat}

    print("Cleaning admissions …")
    clean_adm, quarantined_adm_nos = clean_admissions(
        raw_admissions, raw_pat_pks, clean_pat_pks)
    clean_adm_dict = {r["adm_no"]: r for r in clean_adm}

    print("Cleaning triage …")
    clean_tri = clean_triage(
        raw_triage, raw_adm_pks, clean_adm_dict, quarantined_adm_nos)

    print("Cleaning unit_stays …")
    clean_us = clean_unit_stays(
        raw_unit_stays, raw_adm_pks, clean_adm_dict, quarantined_adm_nos)

    print("Cleaning diagnoses …")
    clean_dx = clean_diagnoses(
        raw_diagnoses, raw_adm_pks, clean_adm_dict, quarantined_adm_nos)

    print("Cleaning discharges …")
    clean_dis = clean_discharges(
        raw_discharges, raw_adm_pks, clean_adm_dict, quarantined_adm_nos)

    print("Cleaning staff …")
    clean_stf = clean_staff(raw_staff)
    
    # ── G. Completed admissions need a primary diagnosis and discharge ──
    primary_adm_nos = {
        r["adm_no"] for r in clean_dx if r["dx_kind"] == "Principal"
    }
    discharged_adm_nos = {r["adm_no"] for r in clean_dis}
    incomplete_adm_nos = {
        r["adm_no"] for r in clean_adm
        if r["adm_state"] != "Open"
        and (r["adm_no"] not in primary_adm_nos
             or r["adm_no"] not in discharged_adm_nos)
    }

    # Remove incomplete admissions and their children before writing exports
    for table, pk, rows in (
        ("admissions", "adm_no", clean_adm),
        ("triage", "triage_no", clean_tri),
        ("unit_stays", "stay_no", clean_us),
        ("diagnoses", "dx_no", clean_dx),
        ("discharges", "dis_no", clean_dis),
    ):
        retained = []
        for row in rows:
            if row["adm_no"] in incomplete_adm_nos:
                if table == "admissions":
                    rule = "incomplete_completed_admission"
                    reason = "Closed admission has no accepted Principal diagnosis or discharge"
                else:
                    rule = "cascade_parent_quarantined"
                    reason = f"adm_no={row['adm_no']} was excluded as an incomplete closed admission"
                _quarantine(table, row[pk], rule, reason, dict(row))
                _summary[table]["clean"] -= 1
            else:
                retained.append(row)
        rows[:] = retained

    # ── Write cleaned CSVs ────────────────────────────────────────────────
    print("Writing clean CSVs …")
    META = ["source_system", "continent", "source_id"]

    _write(CLEAN_DIR / "patients.csv",
           ["pat_no", "given_name", "family_name", "birth_date",
            "sex", "addr", "phone", "kin_name", "kin_phone", "life_flag"] + META,
           clean_pat)

    _write(CLEAN_DIR / "admissions.csv",
           ["adm_no", "pat_no", "adm_ts", "adm_category",
            "arrival_source", "visit_reason", "insurer", "adm_state"] + META,
           clean_adm)

    _write(CLEAN_DIR / "triage.csv",
           ["triage_no", "adm_no", "nurse_code", "triage_ts", "bp",
            "pulse", "resp_rate", "temp_c", "spo2", "pain_0_10",
            "symptoms", "allergies", "current_meds", "priority"] + META,
           clean_tri)

    _write(CLEAN_DIR / "unit_stays.csv",
           ["stay_no", "adm_no", "physician_code", "unit", "ward",
            "room", "bed", "in_ts", "out_ts", "move_reason"] + META,
           clean_us)

    _write(CLEAN_DIR / "diagnoses.csv",
           ["dx_no", "adm_no", "icd9", "physician_code", "dx_ts", "dx_kind"] + META,
           clean_dx)

    _write(CLEAN_DIR / "discharges.csv",
           ["dis_no", "adm_no", "physician_code", "dis_ts", "destination",
            "condition_text", "discharge_meds", "instructions", "appointments"] + META,
           clean_dis)

    _write(CLEAN_DIR / "staff.csv",
           ["staff_code", "given_name", "family_name", "role"] + META,
           clean_stf)

    # ── Write quarantine.csv ─────────────────────────────────────────────
    print("Writing quarantine.csv …")
    _write(CLEAN_DIR / "quarantine.csv",
           ["table", "row_id", "rule", "reason", "raw"],
           _quarantine_rows)

    # ── Write cleaning_log.csv ───────────────────────────────────────────
    print("Writing cleaning_log.csv …")
    _write(CLEAN_DIR / "cleaning_log.csv",
           ["table", "row_id", "field", "old_value", "new_value", "rule"],
           _log_rows)

    # ── Write entity_id_map.csv ──────────────────────────────────────────
    _write(CLEAN_DIR / "entity_id_map.csv",
           ["original_pat_no", "surviving_pat_no"],
           [{"original_pat_no": k, "surviving_pat_no": v}
            for k, v in sorted(entity_id_map.items(), key=lambda x: int(x[0]))])

    # ── Write review_patients.csv ────────────────────────────────────────
    if review_pat:
        base_cols = list(raw_patients[0].keys())
        _write(CLEAN_DIR / "review_patients.csv",
               base_cols + ["note"],
               review_pat)
    else:
        _write(CLEAN_DIR / "review_patients.csv",
               list(raw_patients[0].keys()) + ["note"], [])

    # ── Build cleaning_summary.json ───────────────────────────────────────
    print("Writing cleaning_summary.json …")
    # Reconciliation: raw = clean + quarantined (all rules)
    table_summary = {}
    for table in raw_counts:
        counts = dict(_summary[table])
        # FIELD_* keys are field-level counts (nulled fields), not row counts
        total_q = sum(v for k, v in counts.items()
                      if k != "clean" and not k.startswith("FIELD_"))
        total_c = counts.get("clean", 0)
        gap = raw_counts[table] - total_c - total_q
        table_summary[table] = {
            "raw_rows":        raw_counts[table],
            "clean_rows":      total_c,
            "quarantine_rows": total_q,
            "reconciliation_gap": gap,  # should be 0
            "by_rule":         counts,
        }

    # Overall quarantine counts by rule (across all tables)
    rule_totals: dict = defaultdict(int)
    for row in _quarantine_rows:
        rule_totals[row["rule"]] += 1

    summary_out = {
        "per_table": table_summary,
        "quarantine_by_rule": dict(sorted(rule_totals.items())),
        "total_log_entries":  len(_log_rows),
        "config": {
            "source_system": SOURCE_SYSTEM,
            "continent":     CONTINENT,
            "tz_assumption": (
                "Eastern Standard Time (UTC-5). "
                "Z/UTC suffix on adm_ts stripped; treated as local time "
                "(assumed erroneous data-entry artefact)."
            ),
            "icd9_note": (
                "486.0 excluded from valid set: ICD-9 code 486 has no .0 subcategory. "
                "Full ICD-9 dictionary check pending team delivery."
            ),
            "ambiguous_dates_note": (
                "7 birth_dates flagged in manifest as MM/DD cannot be auto-detected "
                "without an external reference (both parts ≤12 is indistinguishable from "
                "valid DD/MM). These rows remain in clean output with DD/MM interpretation. "
                "Manual review against review_patients.csv recommended."
            ),
        },
    }

    out_path = CLEAN_DIR / "cleaning_summary.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary_out, f, indent=2)

    # ── Print summary ────────────────────────────────────────────────────
    print("\n" + "-" * 46)
    print(f"{'Table':<15} {'Raw':>6} {'Clean':>7} {'Quarantined':>12} {'Gap':>5}")
    print("-" * 46)
    for tbl, s in table_summary.items():
        print(f"{tbl:<15} {s['raw_rows']:>6} {s['clean_rows']:>7} "
              f"{s['quarantine_rows']:>12} {s['reconciliation_gap']:>5}")
    print("-" * 46)
    print(f"Total quarantine rows : {len(_quarantine_rows)}")
    print(f"Total cleaning log    : {len(_log_rows)}")
    print(f"\nOutputs written to {CLEAN_DIR}/")


if __name__ == "__main__":
    main()
