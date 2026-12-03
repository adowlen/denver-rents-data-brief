"""Pull the public source files for the Denver rents brief (2026-12-02).

Downloads:
- Zillow ZORI metro multifamily (smoothed) CSV, files.zillowstatic.com
- Zillow ZORI metro all-homes (single-family + condo + multifamily, smoothed) CSV
- BLS CPI-U all items, U.S. city average, not seasonally adjusted
  (series CUUR0000SA0) via the BLS public API v2, two year ranges merged
  into one tidy CSV.

The Denver permits side is NOT pulled here: it comes from the locality
stack warehouse layer (see code/extract_permits.py), snapshot 2026-12-01.

Writes data/pull_log.json with URLs, pull time, byte counts, sha256.
"""
import hashlib
import json
import time
from datetime import datetime, timezone

import pandas as pd
import requests

PKG = "denver-rents-brief-2026-12-02"
ZORI_MFR_URL = "https://files.zillowstatic.com/research/public_csvs/zori/Metro_zori_uc_mfr_sm_month.csv"
ZORI_ALL_URL = "https://files.zillowstatic.com/research/public_csvs/zori/Metro_zori_uc_sfrcondomfr_sm_month.csv"
BLS_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/CUUR0000SA0"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, path):
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    with open(path, "wb") as f:
        f.write(r.content)
    return len(r.content)


def main():
    log = {"package": PKG, "pulled_at_utc": datetime.now(timezone.utc).isoformat(), "files": []}

    for url, path in [(ZORI_MFR_URL, "data/zori_mfr_raw.csv"), (ZORI_ALL_URL, "data/zori_allhomes_raw.csv")]:
        n = download(url, path)
        log["files"].append({"path": path, "url": url, "bytes": n, "sha256": sha256_file(path)})
        print("downloaded", path, n)

    rows = []
    missing = []
    for start, end in [(2015, 2020), (2021, 2026)]:
        r = requests.get(BLS_URL, params={"startyear": start, "endyear": end}, timeout=60)
        r.raise_for_status()
        payload = r.json()
        assert payload["status"] == "REQUEST_SUCCEEDED", payload["status"]
        for d in payload["Results"]["series"][0]["data"]:
            if d["period"] == "M13":  # annual average row, not a month
                continue
            try:
                value = float(d["value"])
            except (TypeError, ValueError):
                # BLS returns "-" for months it did not publish; record, never impute
                missing.append({"year": int(d["year"]), "month": int(d["period"][1:]), "raw": d["value"]})
                continue
            rows.append({
                "year": int(d["year"]),
                "month": int(d["period"][1:]),
                "cpi_u": value,
            })
        time.sleep(1)
    cpi = pd.DataFrame(rows).sort_values(["year", "month"]).drop_duplicates(["year", "month"])
    cpi.to_csv("data/cpi_u_raw.csv", index=False)
    log["files"].append({
        "path": "data/cpi_u_raw.csv",
        "url": BLS_URL + " (series CUUR0000SA0, ranges 2015-2020 and 2021-2026)",
        "bytes": len(cpi),
        "sha256": sha256_file("data/cpi_u_raw.csv"),
        "note": "rows are months; annual-average M13 rows excluded",
        "months_not_published_by_bls": missing,
    })
    print("cpi months:", len(cpi), cpi.iloc[0].to_dict(), cpi.iloc[-1].to_dict())

    with open("data/pull_log.json", "w") as f:
        json.dump(log, f, indent=1)
    print("pull log written")


if __name__ == "__main__":
    main()
