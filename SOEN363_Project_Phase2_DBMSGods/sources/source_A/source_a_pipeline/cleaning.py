"""Standardize hospital records, classify duplicates, and quarantine records that fail validation."""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import unicodedata
from collections import Counter, defaultdict
# Use the time zone backport on Python 3.7 and 3.8
try:
    from zoneinfo import ZoneInfo
except ImportError:
    from backports.zoneinfo import ZoneInfo

from .config import (DATE_FIELDS, DIAGNOSIS_RANK, FIELD_MAP, ICD9_REFERENCE, ID_FIELDS, LABEL_MAP, MISSING_TOKENS,
                     NAME_FIELDS, NUMERIC_RANGES, PRIMARY_KEY, REQUIRED, SOURCES, STAFF_REFS, TEMPERATURE_UNIT,
                     TIMESTAMP_FIELDS)

UTC = dt.timezone.utc
EXTRACT_UTC = dt.datetime(2025, 11, 1, tzinfo=UTC)
TS_OUT = "%Y-%m-%d %H:%M:%S"
PARTICLES = {"van", "der", "de", "la", "du", "le", "von", "den"}
CHILDREN_OF_ADMISSION = ["discharges", "triage", "unit_stays", "orders", "procedures", "diagnoses", "notes"]


def load_icd9_reference():
    with open(ICD9_REFERENCE, newline="", encoding="utf-8") as f:
        return {r["icd9_code"]: r for r in csv.DictReader(f)}


# ------------------------------------------------------------------ small helpers
def is_missing(v):
    return v is None or (isinstance(v, str) and v.strip().lower() in MISSING_TOKENS)


def collapse(s):
    return " ".join(str(s).split())


def smart_case(s):
    """Restore name casing when a value is entirely upper- or lower-case."""
    if not (s.isupper() or s.islower()):
        return s
    words = s.lower().split(" ")
    return " ".join(w if (i > 0 and w in PARTICLES) else "-".join(p[:1].upper() + p[1:] for p in w.split("-"))
                    for i, w in enumerate(words))


def name_key(s):
    s = unicodedata.normalize("NFKD", collapse(s or "")).encode("ascii", "ignore").decode()
    return s.casefold()


def phone_key(s):
    d = re.sub(r"\D", "", s or "")
    return d[-9:] if len(d) >= 9 else None


def normalize_icd9(raw):
    """Return the dotted ICD-9-CM code for the many ways sources write it, or None."""
    s = re.sub(r"\s+", "", str(raw)).upper()
    if re.fullmatch(r"\d{3,5}", s):                        # '4019' -> '401.9', '0389' -> '038.9', '486' -> '486'
        return s if len(s) == 3 else f"{s[:3]}.{s[3:]}"
    if re.fullmatch(r"V\d{2,4}", s):                       # 'V3000' -> 'V30.00'
        return s if len(s) == 3 else f"{s[:3]}.{s[3:]}"
    m = re.fullmatch(r"(\d{1,3})(?:\.(\d{1,2}))?", s)      # '38.9' -> '038.9' (leading zeros dropped by source)
    if m:
        return m.group(1).zfill(3) + (f".{m.group(2)}" if m.group(2) else "")
    m = re.fullmatch(r"V(\d{2})\.(\d{1,2})", s)
    if m:
        return s
    return None


class Reject(Exception):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code, self.detail = code, detail


# ------------------------------------------------------------------ cleaner
class SourceCleaner:
    def __init__(self, src, records, parse_errors, icd_ref):
        self.src, self.records, self.parse_errors, self.ref = src, records, parse_errors, icd_ref
        self.tz = ZoneInfo(SOURCES[src]["tz"])
        self.quarantine = []
        self.actions = Counter()                      # (entity, issue_code, action) -> count
        self.examples = defaultdict(list)             # issue_code -> [(entity, field, before, after)]
        self.stats = defaultdict(Counter)             # entity -> raw / parse_error / exact_duplicate / ...
        self.seen_ids = defaultdict(set)              # every identifier seen, even if later rejected
        self.clean = {e: {} for e in PRIMARY_KEY}     # entity -> {local_id: record}
        self.raw_of = {}                              # (entity, id) -> raw json
        self.icd9_source = []                         # (source_code, normalized, description)
        self.mute = False                             # True while re-standardizing a conflicting duplicate
        self.pending = defaultdict(list)              # entity -> [(local_id, raw)] same id, different raw text

    # ---------------------------------------------------------------- bookkeeping
    def act(self, entity, code, action, field=None, before=None, after=None):
        if self.mute:
            return
        self.actions[(entity, code, action)] += 1
        if field is not None and len(self.examples[code]) < 3:
            self.examples[code].append((entity, field, before, after))

    def reject(self, entity, lid, code, detail, stage="clean", raw=None):
        rec = self.clean[entity].pop(lid, None)
        self.quarantine.append(dict(stage=stage, source=self.src, entity=entity, local_id=lid, reason_code=code,
                                    reason_detail=detail, raw=raw or self.raw_of.get((entity, lid), "")))
        self.stats[entity]["rejected"] += 1
        return rec

    # ---------------------------------------------------------------- step 1–3
    def run(self):
        for e in self.parse_errors:
            self.quarantine.append(dict(stage="parse", source=self.src, entity=e["entity"], local_id=e.get("local_id"),
                                        reason_code=e["reason"], reason_detail=f"{e['ref']}: {e['detail']}", raw=e["raw"]))
            self.stats[e["entity"]]["raw"] += 1
            self.stats[e["entity"]]["parse_error"] += 1
            if e.get("local_id"):
                self.seen_ids[e["entity"]].add(e["local_id"])
        for entity in ["staff", "icd9", "patients", "admissions"] + CHILDREN_OF_ADMISSION + ["exams"]:
            rows = self.records.get(entity, [])
            self.stats[entity]["raw"] += len(rows)
            for rec in self.dedup(entity, rows):
                self.standardize(entity, rec)
            self.resolve_conflicts(entity)
        self.apply_rules()
        for e, recs in self.clean.items():
            self.stats[e]["accepted"] = len(recs)
        return self

    def dedup(self, entity, rows):
        fmap = FIELD_MAP[self.src][entity]
        pk_src = next(k for k, v in fmap.items() if v == PRIMARY_KEY[entity])
        first = {}
        for r in rows:
            sig = json.dumps({k: v for k, v in r.items() if k != "_ref"}, sort_keys=True, default=str, ensure_ascii=False)
            lid = str(r.get(pk_src)).strip()
            if entity != "icd9":
                self.seen_ids[entity].add(lid)
            if lid in first:
                if first[lid] == sig:
                    self.stats[entity]["exact_duplicate"] += 1
                    self.act(entity, "EXACT_DUPLICATE", "dropped_duplicate")
                else:
                    self.pending[entity].append((lid, r, sig))
                continue
            first[lid] = sig
            yield r

    def resolve_conflicts(self, entity):
        """Same identifier, different raw text. If both records are identical after
        standardization (e.g. 'N/A' vs '' or '05/03/2024 10:00' vs '2024-03-05 10:00'),
        the later one is an equivalent duplicate and is dropped; otherwise it is a genuine
        identifier conflict: the first occurrence is kept and the other is quarantined."""
        for lid, raw, sig in self.pending.pop(entity, []):
            kept = self.clean[entity].get(lid)
            self.mute = True
            try:
                other = self.standardize(entity, raw, commit=False)
            finally:
                self.mute = False
            if kept is not None and other is not None and other == kept:
                self.stats[entity]["equivalent_duplicate"] += 1
                self.act(entity, "EQUIVALENT_DUPLICATE", "dropped_duplicate")
            else:
                self.stats[entity]["id_conflict"] += 1
                self.quarantine.append(dict(stage="clean", source=self.src, entity=entity, local_id=lid,
                                            reason_code="DUPLICATE_ID_CONFLICT",
                                            reason_detail=f"{raw['_ref']}: identifier already used by a record with different content; first occurrence kept",
                                            raw=sig))

    # ---------------------------------------------------------------- step 4: values
    def parse_ts(self, v):
        """Return (UTC string, flag) or raise ValueError."""
        s, flag = (str(v).strip() if not isinstance(v, (int, float)) else v), None
        if self.src == "D" and (isinstance(s, (int, float)) or re.fullmatch(r"\d{12,13}", s)):
            return dt.datetime.fromtimestamp(int(s) / 1000, UTC).strftime(TS_OUT), "EPOCH_MS_CONVERTED"
        if self.src == "A":
            if re.search(r"[+-]\d{2}:?\d{2}$", s):
                aware = dt.datetime.strptime(s, "%m/%d/%Y %I:%M %p %z")
                return aware.astimezone(UTC).strftime(TS_OUT), None
            local = dt.datetime.strptime(s, "%m/%d/%Y %I:%M %p")
        elif self.src == "B":
            try:
                local = dt.datetime.strptime(s, "%d/%m/%Y %H:%M")
            except ValueError:
                local = dt.datetime.strptime(s, "%Y-%m-%d %H:%M")
                flag = "MIXED_DATE_FORMAT"
        else:
            parsed = dt.datetime.fromisoformat(s)
            if parsed.tzinfo is not None:
                return parsed.astimezone(UTC).strftime(TS_OUT), None
            if self.src == "C":
                local, flag = parsed, "TZ_MISSING_ASSUMED_SOURCE_TZ"
            else:                                   # D documents its exports as UTC
                return parsed.replace(tzinfo=UTC).strftime(TS_OUT), "TZ_MISSING_ASSUMED_UTC"
        a, b = local.replace(tzinfo=self.tz, fold=0), local.replace(tzinfo=self.tz, fold=1)
        if a.utcoffset() != b.utcoffset():
            back = a.astimezone(UTC).astimezone(self.tz).replace(tzinfo=None)
            flag = "DST_NONEXISTENT_LOCAL_TIME" if back != local else "DST_AMBIGUOUS_FIRST_OCCURRENCE"
        return a.astimezone(UTC).strftime(TS_OUT), flag

    def parse_date(self, v):
        s = str(v).strip()
        fmts = {"A": ["%m/%d/%Y"], "B": ["%d/%m/%Y", "%Y-%m-%d"]}.get(self.src, ["%Y-%m-%d"])
        for f in fmts:
            try:
                d = dt.datetime.strptime(s, f).date()
                break
            except ValueError:
                continue
        else:
            raise ValueError(s)
        if not (dt.date(1900, 1, 1) <= d <= EXTRACT_UTC.date()):
            raise ValueError(f"{s} outside 1900..extraction date")
        return d.isoformat()

    def label(self, field, v):
        table = {k.casefold(): val for k, val in LABEL_MAP[self.src][field].items()}
        key = collapse(v).casefold()
        if key not in table:
            raise ValueError(f"unknown label {v!r}")
        return table[key]

    def number(self, entity, field, v, rec):
        is_dec = field == "body_temperature"
        if isinstance(v, str):
            s = v.strip()
            if self.src == "B":
                s = s.replace(",", ".")
            if self.src == "D":
                self.act(entity, "NUMBER_STORED_AS_TEXT", "corrected")
            x = float(s)                                   # ValueError for 'abc', '??'
        else:
            x = float(v)
        if not is_dec and x != int(x):
            raise ValueError(f"{v!r} is not an integer")
        if field == "body_temperature":
            unit = TEMPERATURE_UNIT[self.src] or (str(rec.get("temperature_unit") or "C").strip().upper())
            if unit == "F":
                c = round((x - 32) * 5 / 9, 1)
                self.act(entity, "TEMPERATURE_F_TO_C", "corrected", field, v, c)
                x = c
        lo, hi = NUMERIC_RANGES[field]
        if not lo <= x <= hi:
            raise ValueError(f"{v!r} outside plausible range {lo}..{hi}")
        return round(x, 1) if is_dec else int(x)

    def blood_pressure(self, entity, v):
        s = collapse(v)
        m = re.fullmatch(r"(\d{2,3})\s*[/-]\s*(\d{2,3})", s)
        if not m:
            raise ValueError(s)
        sys_, dia = int(m.group(1)), int(m.group(2))
        if not (50 <= sys_ <= 260 and 20 <= dia <= 160 and sys_ > dia):
            raise ValueError(s)
        out = f"{sys_}/{dia}"
        if out != s:
            self.act(entity, "BLOOD_PRESSURE_FORMAT", "corrected", "blood_pressure", s, out)
        return out

    def standardize(self, entity, raw, commit=True):
        fmap = FIELD_MAP[self.src][entity]
        lid = str(raw[next(k for k, v in fmap.items() if v == PRIMARY_KEY[entity])]).strip()
        raw_json = json.dumps({k: v for k, v in raw.items()}, default=str, ensure_ascii=False)
        rec, invalid = {}, {}
        for skey, field in fmap.items():
            v = raw.get(skey)
            if is_missing(v):
                if v is not None and isinstance(v, str) and v.strip() != "" and field not in REQUIRED[entity]:
                    self.act(entity, "MISSING_TOKEN_TO_NULL", "set_null")
                rec[field] = None
                continue
            try:
                rec[field] = self.value(entity, field, v, raw)
            except (ValueError, TypeError, OverflowError) as exc:
                invalid[field] = f"{v!r}: {exc}"
                rec[field] = None
        if entity == "icd9":
            lid = rec.get("icd9_code") or lid
        if not commit:
            ok = all(rec.get(f) is not None for f in REQUIRED[entity])
            if entity == "patients" and rec.get("gender") is None:
                rec["gender"] = "Unknown"
            return rec if ok else None
        self.raw_of[(entity, lid)] = raw_json

        # missing / invalid required values
        if entity == "patients" and rec.get("gender") is None:
            rec["gender"] = "Unknown"
            self.act(entity, "GENDER_MISSING_SET_UNKNOWN", "corrected", "gender", raw.get(next(k for k, f in fmap.items() if f == "gender")), "Unknown")
        for field in REQUIRED[entity]:
            if rec.get(field) is None:
                if field in invalid and field != PRIMARY_KEY[entity] and field in ID_FIELDS and any(
                        str(raw.get(k)).strip() in ids for k, f in fmap.items() if f == field for ids in self.seen_ids.values()):
                    self.clean[entity][lid] = rec
                    self.reject(entity, lid, "PARENT_REJECTED", f"{field}={invalid[field]} (parent record was malformed)")
                    return
                if field in invalid:
                    code = ("INVALID_ICD9_CODE" if field == "icd9_code" else "INVALID_TIMESTAMP" if field in TIMESTAMP_FIELDS
                            else "INVALID_DATE" if field in DATE_FIELDS else "INVALID_IDENTIFIER" if field in ID_FIELDS else "INVALID_VALUE")
                    self.clean[entity][lid] = rec
                    self.reject(entity, lid, code, f"{field}={invalid[field]}")
                else:
                    self.clean[entity][lid] = rec
                    self.reject(entity, lid, "MISSING_REQUIRED", f"{field} is missing")
                return
        for field, why in invalid.items():                  # optional value invalid -> NULL (not invented)
            code = "INVALID_NUMERIC" if field in NUMERIC_RANGES else "INVALID_OPTIONAL_VALUE"
            self.act(entity, code, "set_null", field, why.split(":")[0], None)
        if entity == "icd9":
            self.icd9_entry(rec, raw)
            return
        self.clean[entity][lid] = rec
        return rec

    def value(self, entity, field, v, raw):
        if field in ID_FIELDS:
            s = str(v).strip()
            if not s.isdigit():
                raise ValueError("identifier is not an integer")
            return str(int(s))
        if field in TIMESTAMP_FIELDS:
            out, flag = self.parse_ts(v)
            if flag:
                self.act(entity, flag, "corrected" if flag in ("EPOCH_MS_CONVERTED", "MIXED_DATE_FORMAT") else "flagged", field, v, out)
            return out
        if field in DATE_FIELDS:
            return self.parse_date(v)
        if field == "diagnosis_type":
            out = DIAGNOSIS_RANK[self.src](v)
            if out is None:
                raise ValueError(f"unknown rank {v!r}")
            return out
        if field == "icd9_code":
            code = normalize_icd9(v)
            if code is None or code not in self.ref:
                raise ValueError("not a valid ICD-9-CM code in the reference")
            if code != str(v):
                self.act(entity, "ICD9_CODE_REFORMATTED", "corrected", field, v, code)
            return code
        if field in LABEL_MAP[self.src]:
            out = self.label(field, v)
            if field == "unit_type" and collapse(v).upper() in ("MICU", "SICU"):
                self.act(entity, "ICU_SUBTYPE_MAPPED_TO_ICU", "corrected", field, v, out)
            elif str(v) != collapse(v) or collapse(v) not in LABEL_MAP[self.src][field]:
                self.act(entity, "LABEL_CASE_OR_WHITESPACE", "corrected", field, v, out)
            return out
        if field in NUMERIC_RANGES:
            return self.number(entity, field, v, raw_to_rec(raw, FIELD_MAP[self.src][entity]))
        if field == "blood_pressure":
            return self.blood_pressure(entity, v)
        if field == "temperature_unit":
            return str(v).strip().upper()
        s = collapse(v)
        if field in NAME_FIELDS:
            fixed = smart_case(s)
            if fixed != str(v):
                self.act(entity, "NAME_CASE_OR_WHITESPACE", "corrected", field, v, fixed)
            return fixed
        if s != str(v):
            self.act(entity, "TEXT_WHITESPACE", "corrected")
        return s

    def icd9_entry(self, rec, raw):
        fmap = FIELD_MAP[self.src]["icd9"]
        raw_code = str(raw[next(k for k, f in fmap.items() if f == "icd9_code")])
        code = rec["icd9_code"]
        if code is None:   # rejected inside value()
            return
        ref_long = self.ref[code]["long_description"]
        if rec.get("long_description") and rec["long_description"].casefold() != ref_long.casefold():
            self.act("icd9", "ICD9_DESCRIPTION_MISMATCH_REFERENCE_USED", "corrected", "long_description",
                     rec["long_description"], ref_long)
        self.icd9_source.append((raw_code, code, rec.get("long_description")))
        self.clean["icd9"][code] = rec

    # ---------------------------------------------------------------- step 5: rules
    def parent_reason(self, entity, pid):
        return "PARENT_REJECTED" if pid in self.seen_ids[entity] else "BROKEN_REFERENCE"

    def apply_rules(self):
        C = self.clean
        staff = set(C["staff"])
        # staff references (checked once: the staff list is final after standardization)
        for entity in ["admissions"] + CHILDREN_OF_ADMISSION + ["exams"]:
            for lid, r in list(C[entity].items()):
                for f in STAFF_REFS & set(r):
                    if r[f] is not None and r[f] not in staff:
                        if f == "admitting_professional_id":            # optional relationship
                            self.act(entity, "BROKEN_STAFF_REFERENCE_SET_NULL", "set_null", f, r[f], None)
                            r[f] = None
                        else:
                            self.reject(entity, lid, "BROKEN_STAFF_REFERENCE", f"{f}={r[f]} not in source staff list")
                            break
        # life status / death consistency (derived from recorded facts, never invented)
        for lid, d in C["discharges"].items():
            if d["discharge_destination"] == "Expired":
                a = C["admissions"].get(d["admission_id"])
                p = a and C["patients"].get(a["patient_id"])
                if p and p["life_status"] != "Deceased":
                    self.act("patients", "LIFE_STATUS_DERIVED_FROM_EXPIRED_DISCHARGE", "corrected", "life_status", p["life_status"], "Deceased")
                    p["life_status"] = "Deceased"
                if p and not p.get("date_of_death"):
                    p["date_of_death"] = d["discharge_datetime"]
                    self.act("patients", "DATE_OF_DEATH_FROM_DISCHARGE", "corrected")
        for p in C["patients"].values():
            if p.get("life_status") is None:
                p["life_status"] = "Deceased" if p.get("date_of_death") else "Alive"
                self.act("patients", "LIFE_STATUS_MISSING_DERIVED", "corrected")

        changed = True
        while changed:
            n_before = sum(len(v) for v in C.values())
            self.rule_pass()
            changed = sum(len(v) for v in C.values()) != n_before

    def rule_pass(self):
        C = self.clean
        P, A = C["patients"], C["admissions"]
        # parents
        for lid, a in list(A.items()):
            if a["patient_id"] not in P:
                self.reject("admissions", lid, self.parent_reason("patients", a["patient_id"]), f"patient {a['patient_id']} not available")
        for entity in CHILDREN_OF_ADMISSION:
            for lid, r in list(C[entity].items()):
                if r["admission_id"] not in A:
                    self.reject(entity, lid, self.parent_reason("admissions", r["admission_id"]), f"admission {r['admission_id']} not available")
        for lid, e in list(C["exams"].items()):
            if e["order_id"] not in C["orders"]:
                self.reject("exams", lid, self.parent_reason("orders", e["order_id"]), f"order {e['order_id']} not available")
        # patient/admission agreement where both identifiers are stored (source B diagnoses)
        for lid, d in list(C["diagnoses"].items()):
            if d.get("patient_id") and d["admission_id"] in A and d["patient_id"] != A[d["admission_id"]]["patient_id"]:
                self.reject("diagnoses", lid, "PATIENT_ADMISSION_MISMATCH",
                            f"diagnosis patient {d['patient_id']} but admission {d['admission_id']} belongs to patient {A[d['admission_id']]['patient_id']}")
        # admission-level chronology and status
        dis_by_adm = {d["admission_id"]: (lid, d) for lid, d in C["discharges"].items()}
        for lid, a in list(A.items()):
            p = P[a["patient_id"]]
            born = dt.date.fromisoformat(p["date_of_birth"]) - dt.timedelta(days=1)   # birth date is local; timestamps are UTC
            if a["admission_datetime"][:10] < born.isoformat():
                self.reject("admissions", lid, "CHRONOLOGY_ADMISSION_BEFORE_BIRTH", f"admitted {a['admission_datetime']}, born {p['date_of_birth']}")
                continue
            if p.get("date_of_death") and a["admission_datetime"] > p["date_of_death"]:
                self.reject("admissions", lid, "CHRONOLOGY_ADMISSION_AFTER_DEATH", f"admitted {a['admission_datetime']}, died {p['date_of_death']}")
                continue
            if a.get("admission_status") is None:
                a["admission_status"] = "Completed" if lid in dis_by_adm else "Active"
                self.act("admissions", "STATUS_DERIVED_FROM_DISCHARGE", "corrected")
            disc = dis_by_adm.get(lid)
            if disc and disc[1]["discharge_datetime"] <= a["admission_datetime"]:
                self.reject("discharges", disc[0], "CHRONOLOGY_DISCHARGE_BEFORE_ADMISSION",
                            f"discharged {disc[1]['discharge_datetime']} <= admitted {a['admission_datetime']}")
                self.reject("admissions", lid, "DISCHARGE_REJECTED", "completed admission without a valid discharge record")
                continue
            if a["admission_status"] == "Completed" and not disc:
                self.reject("admissions", lid, "STATUS_DISCHARGE_MISMATCH", "status Completed but no valid discharge record")
            elif a["admission_status"] == "Active" and disc:
                self.reject("admissions", lid, "STATUS_DISCHARGE_MISMATCH", "status Active but a discharge record exists")
        # events within the admission period
        period = {}
        for lid, a in A.items():
            d = dis_by_adm.get(lid)
            period[lid] = (a["admission_datetime"], d[1]["discharge_datetime"] if d else None)

        def outside(adm, t):
            lo, hi = period[adm]
            return t < lo or (hi is not None and t > hi)

        for lid, u in list(C["unit_stays"].items()):
            if u["admission_id"] not in period:
                continue
            if u["exit_datetime"] and u["exit_datetime"] <= u["entry_datetime"]:
                self.reject("unit_stays", lid, "CHRONOLOGY_EXIT_BEFORE_ENTRY", f"entry {u['entry_datetime']} exit {u['exit_datetime']}")
            elif outside(u["admission_id"], u["entry_datetime"]) or (u["exit_datetime"] and outside(u["admission_id"], u["exit_datetime"])):
                self.reject("unit_stays", lid, "CHRONOLOGY_OUTSIDE_ADMISSION", f"stay {u['entry_datetime']}..{u['exit_datetime']} vs admission {period[u['admission_id']]}")
        checks = [("triage", "assessment_datetime"), ("orders", "requested_date_time"), ("procedures", "procedure_date_time"),
                  ("diagnoses", "diagnosis_datetime"), ("notes", "creation_datetime")]
        for entity, f in checks:
            for lid, r in list(C[entity].items()):
                if r["admission_id"] in period and outside(r["admission_id"], r[f]):
                    self.reject(entity, lid, "CHRONOLOGY_OUTSIDE_ADMISSION", f"{f}={r[f]} vs admission {period[r['admission_id']]}")
        for lid, e in list(C["exams"].items()):
            o = C["orders"].get(e["order_id"])
            if o and o["admission_id"] in period and outside(o["admission_id"], e["examined_datetime"]):
                self.reject("exams", lid, "CHRONOLOGY_OUTSIDE_ADMISSION", f"examined {e['examined_datetime']} vs admission {period[o['admission_id']]}")
        # diagnoses: one primary per admission, no repeated code
        by_adm = defaultdict(list)
        for lid, d in C["diagnoses"].items():
            by_adm[d["admission_id"]].append((d["diagnosis_datetime"], int(lid), lid, d))
        for adm, items in by_adm.items():
            items.sort()
            seen_codes, primary = set(), None
            for _, _, lid, d in items:
                if d["icd9_code"] in seen_codes:
                    self.reject("diagnoses", lid, "DUPLICATE_DIAGNOSIS_CODE", f"code {d['icd9_code']} already recorded for admission {adm}")
                    continue
                if d["diagnosis_type"] == "Primary":
                    if primary:
                        self.reject("diagnoses", lid, "MULTIPLE_PRIMARY_DIAGNOSES", f"admission {adm} already has primary {primary}")
                        continue
                    primary = d["icd9_code"]
                seen_codes.add(d["icd9_code"])
        has_primary = {d["admission_id"] for d in C["diagnoses"].values() if d["diagnosis_type"] == "Primary"}
        for lid, a in list(A.items()):
            if a["admission_status"] == "Completed" and lid not in has_primary:
                self.reject("admissions", lid, "NO_PRIMARY_DIAGNOSIS", "completed admission has no valid primary ICD-9 diagnosis")


def raw_to_rec(raw, fmap):
    return {fmap[k]: v for k, v in raw.items() if k in fmap}


def clean_all(loaded):
    ref = load_icd9_reference()
    return {s: SourceCleaner(s, recs, errs, ref).run() for s, (recs, errs) in loaded.items()}, ref
