"""Extract the Denver permits side from the locality stack warehouse.

Run with the data venv python (has pyarrow):
  ~/workspace/tools/venv-data/bin/python code/extract_permits.py

Reads ONLY the cleaned permits layer built from the 2026-12-01 snapshot
(stack/denver/layers/permits_clean.parquet, 80,182 rows) and writes the
columns this brief uses to data/permits_extract.csv, plus provenance
(layer path, sha256, row count) into data/pull_log.json (appended key
"permits_layer"). The layer itself was built and verified by the stack
refresh of 2026-12-01; this brief does not re-pull the source service.
"""
import hashlib
import json
import os

import pandas as pd

LAYER = "/home/hatch/workspace/goals/daily-civic-data-brief/hidden_files/stack/denver/layers/permits_clean.parquet"
COLS = ["OBJECTID", "PERMIT_NUM", "CLASS", "UNITS", "DATE_ISSUED", "DATE_RECEIVED",
        "FINAL_DATE", "date", "active", "cls", "is_new_building", "in_brief_window",
        "NEIGHBORHOOD", "VALUATION"]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    df = pd.read_parquet(LAYER, columns=COLS)
    assert len(df) == 80182, len(df)
    df.to_csv("data/permits_extract.csv", index=False)
    entry = {
        "path": "data/permits_extract.csv",
        "source_layer": LAYER,
        "source_snapshot_date": "2026-12-01",
        "layer_rows": int(len(df)),
        "layer_sha256": sha256_file(LAYER),
        "columns": COLS,
    }
    log_path = "data/pull_log.json"
    log = json.load(open(log_path)) if os.path.exists(log_path) else {}
    log["permits_layer"] = entry
    with open(log_path, "w") as f:
        json.dump(log, f, indent=1)
    print("permits extract written:", len(df), "rows")


if __name__ == "__main__":
    main()
