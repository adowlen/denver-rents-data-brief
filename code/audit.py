"""Pre-flight audit (Standards Section 10.1/10.2) for the Denver rents brief.

Runs BEFORE build_stats.py. Verifies data invariants on the three sources
(ZORI, BLS CPI-U, Denver permits layer extract) and writes the full
evidence to data/audit_output.txt. Any failed assert stops the build.
"""
import io
import json
import sys
from collections import Counter

import numpy as np
import pandas as pd

out = io.StringIO()


def log(*a):
    print(*a)
    print(*a, file=out)


def month_cols(df):
    return [c for c in df.columns if c[0].isdigit()]


# ---------------- ZORI ----------------
for name, path in [("mfr", "data/zori_mfr_raw.csv"), ("allhomes", "data/zori_allhomes_raw.csv")]:
    df = pd.read_csv(path)
    cols = month_cols(df)
    log(f"ZORI {name}: rows={len(df)} month_cols={len(cols)} range={cols[0]}..{cols[-1]}")
    log(f"ZORI {name}: RegionType counter={Counter(df['RegionType'].astype(str))}")
    den = df[(df["RegionID"] == 394530) & (df["RegionType"] == "msa")]
    us = df[df["RegionType"] == "country"]
    assert len(den) == 1 and len(us) == 1, (len(den), len(us))
    assert den.iloc[0]["RegionName"] == "Denver, CO"
    for label, row in [("Denver", den.iloc[0]), ("US", us.iloc[0])]:
        vals = pd.to_numeric(row[cols], errors="coerce")
        assert vals.notna().all(), f"{name} {label}: null ZORI months present"
        assert (vals > 0).all(), f"{name} {label}: non-positive ZORI value"
    # month columns contiguous monthly from 2015-01 to 2026-10
    expect = pd.period_range("2015-01", "2026-10", freq="M").astype(str)
    got = [c[:7] for c in cols]
    assert got == list(expect), f"{name}: month columns not contiguous"
    log(f"ZORI {name}: Denver and US rows unique; all 142 months present, positive, contiguous")

# ---------------- CPI ----------------
cpi = pd.read_csv("data/cpi_u_raw.csv")
cpi["ym"] = cpi["year"].astype(int).astype(str) + "-" + cpi["month"].astype(int).astype(str).str.zfill(2)
expect = [str(p) for p in pd.period_range("2015-01", "2026-10", freq="M")]
missing = [m for m in expect if m not in set(cpi["ym"])]
log(f"CPI: rows={len(cpi)} expected_months={len(expect)} missing={missing}")
assert missing == ["2025-10"], missing  # the only unpublished month in the window
assert (cpi["cpi_u"] > 0).all()
assert cpi["ym"].is_unique
log("CPI: all published values positive and unique; 2025-10 recorded as not published, never imputed")

# ---------------- Permits ----------------
p = pd.read_csv("data/permits_extract.csv", low_memory=False)
log(f"Permits extract rows={len(p)}")
assert len(p) == 80182
log(f"CLASS counter={Counter(p['CLASS'].astype(str))}")
log(f"cls counter={Counter(p['cls'].astype(str))}")
log(f"active counter={Counter(p['active'].astype(str))}")
log(f"is_new_building counter={Counter(p['is_new_building'].astype(str))}")

# UNITS sentinel handling: raw strings; 0, negatives, non-numerics -> None ("unknown"),
# excluded from every total; UNITS feeds no rate in this brief.
units_num = pd.to_numeric(p["UNITS"], errors="coerce")
units_num = units_num.where(units_num > 0, np.nan)
log(f"UNITS raw top values={Counter(p['UNITS'].astype(str)).most_common(10)}")
log(f"UNITS numeric-positive rows={int(units_num.notna().sum())} of {len(p)}; "
    f"share of numeric values equal to 1: {(units_num == 1).sum() / units_num.notna().sum():.4f}; "
    f"max={units_num.max()}")
n_neg_or_zero = int((pd.to_numeric(p['UNITS'], errors='coerce') <= 0).sum())
log(f"UNITS zero/negative rows mapped to unknown: {n_neg_or_zero}")

# Dates: epoch milliseconds at source; the layer's `date` column is DATE_ISSUED parsed.
p["issued"] = pd.to_datetime(p["date"])
p["received"] = pd.to_datetime(p["DATE_RECEIVED"], unit="ms", utc=True).dt.tz_localize(None)
in_window = p[(p["issued"] >= "2020-01-01") & (p["issued"] <= "2026-11-29")]
log(f"Permits issued in brief window 2020-01-01..2026-11-29: {len(in_window)}")
dur = (in_window["issued"] - in_window["received"]).dt.total_seconds() / 86400.0
neg = in_window[dur < 0]
zero = in_window[dur == 0]
log(f"Duration received->issued: negative={len(neg)} zero={len(zero)} positive={int((dur > 0).sum())} "
    f"missing_received={int(in_window['DATE_RECEIVED'].isna().sum())}")
# Polarity sample (Section 10.1 item 2): 3 kept vs 3 excluded rows printed for eyeball check
sample_cols = ["PERMIT_NUM", "DATE_RECEIVED", "date", "CLASS"]
log("Polarity sample, kept (duration >= 0):")
log(in_window[dur >= 0][sample_cols].head(3).to_string(index=False))
log("Polarity sample, excluded (duration < 0):")
log(neg[sample_cols].head(3).to_string(index=False))
# Negative durations: 3,276 of 3,277 sit at exactly -1 day. DATE_RECEIVED is stored
# as a whole-day epoch (midnight UTC) while the layer's issued date is the Denver
# calendar date, so the two fields are aligned one day apart at date granularity:
# the -1 cluster is permits issued within about a day of the recorded received
# date, not a polarity error (the polarity sample above shows the inequality
# direction is otherwise consistent). Treatment, applied in build_stats and
# disclosed in the brief: durations are whole days, the -1 cluster is clamped
# to 0, and the single record below -1 day (a -93 day outlier) is excluded
# from duration statistics and counted here.
n_neg1 = int(((dur >= -2) & (dur < 0)).sum())
n_neg_deep = int((dur < -2).sum())
log(f"Negative-duration split: within 2 days below zero (the alignment cluster, "
    f"some stamped a second past midnight) = {n_neg1}; below -2 days = {n_neg_deep}")
log(f"Deep-negative durations sorted: {sorted(dur[dur < -2].round(0).astype(int).tolist())}")
assert n_neg_deep <= 10, f"deep negative durations: {n_neg_deep}"
assert n_neg1 + n_neg_deep == len(neg)

# Denominator discipline: yearly counts must sum to the window total (asserted in build too)
nb = in_window[in_window["is_new_building"] == True]  # noqa: E712
nb_active = nb[nb["active"] == True]  # noqa: E712
log(f"New-building permits in window (active + cancelled): {len(nb)}; active only: {len(nb_active)}; "
    f"active in window, all classes: {int(in_window['active'].sum())}")
# Window reconciliation (Section 12.5): the layer's own in_brief_window flag marks the
# earlier published briefs' window (2020-01-01 to 2026-10-12) and counts 31,200 rows.
# This brief uses the full snapshot (issued through 2026-11-29, the last issue date in
# the December 1, 2026 snapshot) and counts 31,643 rows in window. Both counts are
# printed here so the two window definitions are never silently interchanged.
flag_rows = int((p["in_brief_window"] == True).sum())  # noqa: E712
log(f"Window reconciliation: layer in_brief_window flag (2020-01-01..2026-10-12) = {flag_rows} rows; "
    f"this brief's window (2020-01-01..2026-11-29) = {len(in_window)} rows")

log("AUDIT PASS")
with open("data/audit_output.txt", "w") as f:
    f.write(out.getvalue())
print("audit output written to data/audit_output.txt")
