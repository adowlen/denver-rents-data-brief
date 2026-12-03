"""Independent verification for the Denver rents brief.

Separate implementation, standard library only (csv, json, statistics,
datetime). Recomputes the decisive figures from the raw source files and
compares them to stats.json. Writes data/verify_independent_output.json.
Never imports the builder's code.
"""
import csv
import json
import statistics
from datetime import datetime, timezone

CHECKS = []


def check(name, got, want, tol=0.011):
    ok = got is not None and abs(got - want) <= tol
    CHECKS.append({"check": name, "got": got, "want": want, "pass": ok})
    return ok


def pct(new, old):
    return round((new / old - 1) * 100, 2)


def zori_row(path, region_id=None, region_type=None):
    with open(path) as f:
        for row in csv.DictReader(f):
            if region_id is not None and row["RegionID"] == str(region_id):
                return row
            if region_type == "country" and row["RegionType"] == "country":
                return row
    return None


def cpi_map():
    m = {}
    with open("data/cpi_u_raw.csv") as f:
        for row in csv.DictReader(f):
            m[f"{int(float(row['year']))}-{int(float(row['month'])):02d}"] = float(row["cpi_u"])
    return m


def main():
    stats = json.load(open("stats.json"))
    cpi = cpi_map()
    den = zori_row("data/zori_mfr_raw.csv", region_id=394530)
    us = zori_row("data/zori_mfr_raw.csv", region_type="country")
    mfr = stats["rent"]["mfr"]

    check("denver_mfr_nominal_oct2026", float(den["2026-10-31"]), mfr["denver_nominal_latest"]["value"], 0.01)
    check("us_mfr_nominal_oct2026", float(us["2026-10-31"]), mfr["us_nominal_latest"]["value"], 0.01)
    check("denver_nominal_yoy_oct_pct", pct(float(den["2026-10-31"]), float(den["2025-10-31"])), mfr["denver_nominal_yoy_pct_oct"])
    real = lambda row, ym: float(row[ym + "-31" if ym != "2026-09" and ym != "2025-09" else ym + "-30"]) / cpi[ym] * 100  # noqa: E731
    check("denver_real_4y_oct_pct", pct(real(den, "2026-10"), real(den, "2022-10")), mfr["denver_real_change_4y_pct_oct"])
    check("denver_real_10y_oct_pct", pct(real(den, "2026-10"), real(den, "2016-10")), mfr["denver_real_change_10y_pct_oct"])
    check("us_real_4y_oct_pct", pct(real(us, "2026-10"), real(us, "2022-10")), mfr["us_real_change_4y_pct_oct"])
    check("us_real_10y_oct_pct", pct(real(us, "2026-10"), real(us, "2016-10")), mfr["us_real_change_10y_pct_oct"])
    check("denver_real_1y_sep_pct", pct(float(den["2026-09-30"]) / cpi["2026-09"], float(den["2025-09-30"]) / cpi["2025-09"]), mfr["denver_real_change_1y_pct_sep"])
    check("denver_level_vs_us_pct", pct(float(den["2026-10-31"]), float(us["2026-10-31"])), mfr["denver_level_vs_us_pct"])

    # Permits: recount from the extract with csv only
    counts = {}
    durations = {}
    total_window = 0
    with open("data/permits_extract.csv") as f:
        for row in csv.DictReader(f):
            issued = datetime.fromisoformat(row["date"])
            if not (datetime(2020, 1, 1) <= issued <= datetime(2026, 11, 29)):
                continue
            total_window += 1
            if row["active"] != "True" or row["is_new_building"] != "True":
                continue
            counts[issued.year] = counts.get(issued.year, 0) + 1
            received = datetime.fromtimestamp(int(row["DATE_RECEIVED"]) / 1000, tz=timezone.utc).replace(tzinfo=None)
            dur = (issued - received).total_seconds() / 86400.0
            if dur < -2:
                continue
            durations.setdefault(issued.year, []).append(max(dur, 0.0))
    want_counts = {int(k): v for k, v in stats["permits"]["new_building_by_year"].items()}
    check("permits_rows_in_window", total_window, stats["permits"]["rows_in_window"], 0)
    for year in (2020, 2021, 2022, 2023, 2024, 2025, 2026):
        check(f"new_building_{year}", counts.get(year, 0), want_counts[year], 0)
    check("median_days_nb_2021", statistics.median(durations[2021]),
          stats["permits"]["velocity_new_building"]["median_days_by_year"]["2021"], 0.51)
    check("median_days_nb_2025", statistics.median(durations[2025]),
          stats["permits"]["velocity_new_building"]["median_days_by_year"]["2025"], 0.51)

    out = {"all_pass": all(c["pass"] for c in CHECKS), "checks": CHECKS}
    with open("data/verify_independent_output.json", "w") as f:
        json.dump(out, f, indent=1)
    print("VERIFY", "PASS" if out["all_pass"] else "FAIL", f"({sum(c['pass'] for c in CHECKS)}/{len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
