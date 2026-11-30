"""Rebuild the Source A staging JSON from the original pipe-delimited TXT files."""
import argparse
import json
from pathlib import Path

from source_a_pipeline.cleaning import SourceCleaner, load_icd9_reference
from source_a_pipeline.config import SOURCES
from source_a_pipeline.loaders import A_FILES, load_A


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path(__file__).resolve().parent / "data/raw/source_A_europe")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "rebuilt/source_A.json")
    args = parser.parse_args()
    records, errors = load_A(args.input)
    reference = load_icd9_reference()
    cleaned = SourceCleaner("A", records, errors, reference).run()
    original_codes = {code: raw for raw, code, _ in cleaned.icd9_source}
    entities = {}
    # Rebuild each entity while keeping its original identifier and raw reference
    for entity in A_FILES.values():
        rows = []
        for key, values in cleaned.clean[entity].items():
            raw = json.loads(cleaned.raw_of[entity, key])
            row = dict(source_local_id=key, raw_ref=raw["_ref"], **values)
            if entity == "icd9":
                row["source_local_id"] = original_codes[key]
                row.update(reference[key])
            rows.append(row)
        entities[entity] = rows

    system = SOURCES["A"]
    metadata = dict(code="A", continent=system["continent"], country=system["country"],
                    hospital=system["hospital"], raw_format="TXT", time_zone=system["tz"],
                    cleaned_timestamp_zone="UTC")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    export = dict(source=metadata, entities=entities)
    args.output.write_bytes((json.dumps(export, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    quarantine = args.output.with_suffix(".quarantine.json")
    quarantine.write_text(json.dumps(cleaned.quarantine, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{sum(map(len, entities.values())):,} accepted, {len(cleaned.quarantine):,} quarantined")


if __name__ == "__main__":
    main()
