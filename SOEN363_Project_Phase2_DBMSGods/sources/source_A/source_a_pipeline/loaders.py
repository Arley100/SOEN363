from __future__ import annotations

import json

from .config import FIELD_MAP, PRIMARY_KEY


def _pk_source_name(src, entity):
    canon = PRIMARY_KEY[entity]
    for k, v in FIELD_MAP[src][entity].items():
        if v == canon:
            return k
    raise KeyError(entity)


def _check_id(src, entity, rec, errors, ref):
    """Identifier must be present and integer-like (ICD-9 codes excepted)."""
    if entity == "icd9":
        return True
    key = _pk_source_name(src, entity)
    v = rec.get(key)
    s = "" if v is None else str(v).strip()
    if not s.isdigit():
        errors.append(dict(entity=entity, ref=ref, reason="MALFORMED_IDENTIFIER", local_id=s or None,
                           detail=f"{key}={v!r} is missing or not an integer", raw=json.dumps(rec, default=str, ensure_ascii=False)))
        return False
    return True


# ------------------------------------------------------------------ Source A: TXT
A_FILES = {"patients.txt": "patients", "staff.txt": "staff", "icd9_codes.txt": "icd9", "admissions.txt": "admissions",
           "triage.txt": "triage", "unit_stays.txt": "unit_stays", "dx_orders.txt": "orders", "radiology.txt": "exams",
           "procedures.txt": "procedures", "diagnoses.txt": "diagnoses", "notes.txt": "notes", "discharges.txt": "discharges"}


def load_A(base):
    """Pipe-delimited text. Lines starting with '#' are metadata comments; the first
    non-comment line is the header; every other line is one record with exactly
    len(header) fields. Lines with a different field count are malformed."""
    records, errors = {}, []
    for fname, entity in A_FILES.items():
        rows, header = [], None
        with open(base / fname, "rb") as f:
            for lineno, raw_line in enumerate(f, start=1):
                try:
                    line = raw_line.decode("utf-8")
                except UnicodeDecodeError:
                    errors.append(dict(entity=entity, ref=f"{fname}:{lineno}", reason="INVALID_UTF8",
                                       detail="Invalid UTF-8 in source line", raw=raw_line.hex()))
                    continue
                line = line.rstrip("\r\n")
                if not line.strip() or line.startswith("#"):
                    continue
                parts = line.split("|")
                if header is None:
                    header = [h.strip() for h in parts]
                    continue
                ref = f"{fname}:{lineno}"
                if len(parts) != len(header):
                    errors.append(dict(entity=entity, ref=ref, reason="WRONG_FIELD_COUNT",
                                       detail=f"expected {len(header)} fields, found {len(parts)}", raw=line))
                    continue
                rec = dict(zip(header, parts))
                rec["_ref"] = ref
                if _check_id("A", entity, rec, errors, ref):
                    rows.append(rec)
        records[entity] = rows
    return records, errors


