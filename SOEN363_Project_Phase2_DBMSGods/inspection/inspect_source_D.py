from pathlib import Path
import json
import pandas as pd

PROJECT_FOLDER = Path(__file__).resolve().parents[1]
SOURCE_FOLDER = PROJECT_FOLDER / "sources/source_D"

# Inspect the original JSON before cleaning
raw = json.loads((SOURCE_FOLDER / "continent-d.json").read_text(encoding="utf-8"))
profiles = []
total = 0
for entity, records in raw.items():
    frame = pd.DataFrame(records)
    key = frame.columns[0]
    total += len(frame)
    print(entity, "| records:", len(frame), "| missing IDs:", frame[key].isna().sum(),
          "| duplicate IDs:", frame[key].duplicated().sum())
    # Save field types and missing values for the initial profile
    for column in frame.columns:
        profiles.append({"entity": entity, "records": len(frame), "field": column,
                         "inferred_type": str(frame[column].dtype),
                         "missing": int(frame[column].isna().sum()),
                         "blank": int(frame[column].astype(str).str.strip().eq("").sum())})
output = PROJECT_FOLDER / "validation_results/source_D"
output.mkdir(parents=True, exist_ok=True)
pd.DataFrame(profiles).to_csv(output / "input_profile.csv", index=False)
print("Raw entity records:", total)
print("Required source size: 5000 to 10000 |", "PASS" if 5000 <= total <= 10000 else "FAIL")
