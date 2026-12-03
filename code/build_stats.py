"""Build stats.json for the Denver rents brief (2026-12-02).

Every figure in brief-draft.md comes from this file. Sources:
- data/zori_mfr_raw.csv / data/zori_allhomes_raw.csv (Zillow ZORI, pulled 2026-12-02)
- data/cpi_u_raw.csv (BLS CPI-U CUUR0000SA0; 2025-10 never published, never imputed)
- data/permits_extract.csv (Denver stack permits layer, snapshot 2026-12-01)

Real (inflation-adjusted) figures deflate nominal ZORI by CPI-U for the
same month. The latest month with a full 12-month CPI pair is 2026-09
(2025-10 CPI does not exist); 4-year and 10-year real changes ending
2026-10 are computable because 2022-10 and 2016-10 CPI exist.
"""
import json

import numpy as np
import pandas as pd

LATEST = "2026-10"


def zori_series(path):
    df = pd.read_csv(path)
    cols = [c for c in df.columns if c[0].isdigit()]
    den = df[(df["RegionID"] == 394530) & (df["RegionType"] == "msa")].iloc[0]
    us = df[df["RegionType"] == "country"].iloc[0]
    idx = pd.PeriodIndex([c[:7] for c in cols], freq="M")
    return (pd.Series(pd.to_numeric(den[cols]).values, index=idx, name="Denver"),
            pd.Series(pd.to_numeric(us[cols]).values, index=idx, name="US"))


def pct(new, old):
    return round(float((new / old - 1) * 100), 2)


def main():
    stats = {"package": "denver-rents-brief-2026-12-02"}

    cpi_df = pd.read_csv("data/cpi_u_raw.csv")
    cpi = pd.Series(cpi_df["cpi_u"].values,
                    index=pd.PeriodIndex([f"{int(y)}-{int(m):02d}" for y, m in zip(cpi_df["year"], cpi_df["month"])], freq="M"))
    stats["cpi"] = {
        "series": "BLS CPI-U, all items, U.S. city average, not seasonally adjusted (CUUR0000SA0)",
        "months_present": int(len(cpi)),
        "missing_months": ["2025-10"],
        "latest": {"month": LATEST, "value": float(cpi[LATEST])},
        "2022-10": float(cpi["2022-10"]), "2016-10": float(cpi["2016-10"]),
        "2025-09": float(cpi["2025-09"]), "2026-09": float(cpi["2026-09"]),
    }

    rent = {}
    for key, path in [("mfr", "data/zori_mfr_raw.csv"), ("allhomes", "data/zori_allhomes_raw.csv")]:
        den, us = zori_series(path)
        real_den = den / cpi * 100
        real_us = us / cpi * 100
        q = lambda s, y, qtr: float(s[[f"{y}-{m:02d}" for m in qtr]].mean())  # noqa: E731
        qmonths = {1: (1, 2, 3), 2: (4, 5, 6), 3: (7, 8, 9), 4: (10, 11, 12)}
        real_q_den = {f"{y}Q3": q(real_den, y, qmonths[3]) for y in (2022, 2026)}
        rent[key] = {
            "denver_nominal_latest": {"month": LATEST, "value": round(float(den[LATEST]), 2)},
            "us_nominal_latest": {"month": LATEST, "value": round(float(us[LATEST]), 2)},
            "denver_level_vs_us_pct": pct(den[LATEST], us[LATEST]),
            "denver_nominal_change_4y_pct_oct": pct(den[LATEST], den["2022-10"]),
            "us_nominal_change_4y_pct_oct": pct(us[LATEST], us["2022-10"]),
            "denver_nominal_yoy_pct_oct": pct(den[LATEST], den["2025-10"]),
            "us_nominal_yoy_pct_oct": pct(us[LATEST], us["2025-10"]),
            "denver_nominal_sep2026": round(float(den["2026-09"]), 2),
            "denver_real_change_1y_pct_sep": pct(real_den["2026-09"], real_den["2025-09"]),
            "us_real_change_1y_pct_sep": pct(real_us["2026-09"], real_us["2025-09"]),
            "denver_real_change_4y_pct_oct": pct(real_den[LATEST], real_den["2022-10"]),
            "us_real_change_4y_pct_oct": pct(real_us[LATEST], real_us["2022-10"]),
            "denver_real_change_10y_pct_oct": pct(real_den[LATEST], real_den["2016-10"]),
            "us_real_change_10y_pct_oct": pct(real_us[LATEST], real_us["2016-10"]),
            "denver_real_q3_change_4y_pct": pct(real_q_den["2026Q3"], real_q_den["2022Q3"]),
            "denver_real_in_oct2016_dollars_latest": round(float(real_den[LATEST] / 100 * cpi["2016-10"]), 2),
            "denver_nominal_oct2016": round(float(den["2016-10"]), 2),
            "denver_real_peak": {"month": str(real_den.idxmax()), "value_oct2016_dollars": round(float(real_den.max() / 100 * cpi["2016-10"]), 2)},
            "denver_nominal_peak": {"month": str(den.idxmax()), "value": round(float(den.max()), 2)},
            "denver_real_change_from_peak_pct": pct(real_den[LATEST], real_den.max()),
            "monthly_real_saving_vs_peak_oct2016_dollars": round(float((real_den.max() - real_den[LATEST]) / 100 * cpi["2016-10"]), 2),
        }
    stats["rent"] = rent

    # ---------------- Permits ----------------
    p = pd.read_csv("data/permits_extract.csv", low_memory=False)
    p["issued"] = pd.to_datetime(p["date"])
    p["received"] = pd.to_datetime(p["DATE_RECEIVED"], unit="ms", utc=True).dt.tz_localize(None)
    w = p[(p["issued"] >= "2020-01-01") & (p["issued"] <= "2026-11-29")].copy()
    act = w[w["active"] == True].copy()  # noqa: E712
    nb = act[act["is_new_building"] == True].copy()  # noqa: E712

    def by_year(df):
        s = df.groupby(df["issued"].dt.year).size()
        return {str(int(k)): int(v) for k, v in s.items()}

    def velocity(df):
        d = (df["issued"] - df["received"]).dt.total_seconds() / 86400.0
        d = d[d >= -2]  # drop the single -93 day outlier, counted in the audit
        d = d.clip(lower=0)  # the -1 day alignment cluster counts as 0 days
        g = pd.DataFrame({"year": df.loc[d.index, "issued"].dt.year, "dur": d})
        med = g.groupby("year")["dur"].median()
        within30 = g.assign(w=g["dur"] <= 30).groupby("year")["w"].mean() * 100
        return ({"median_days_by_year": {str(int(k)): float(v) for k, v in med.items()},
                 "within_30_days_pct_by_year": {str(int(k)): round(float(v), 1) for k, v in within30.items()},
                 "n": int(len(g))})

    units_num = pd.to_numeric(nb["UNITS"], errors="coerce")
    units_num = units_num.where(units_num > 0, np.nan)
    stats["permits"] = {
        "source": "City and County of Denver residential construction permits (ODC_DEV_RESIDENTIALCONSTPERMIT_P), via the Machine Readable locality stack permits layer, snapshot 2026-12-01",
        "layer_rows_total": int(len(p)),
        "window": {"start": "2020-01-01", "end": "2026-11-29", "basis": "DATE_ISSUED; 2026 is a partial year ending 2026-11-29, the last issue date in the snapshot"},
        "rows_in_window": int(len(w)),
        "active_in_window": int(len(act)),
        "cancelled_in_window": int(len(w) - len(act)),
        "new_building_active_total": int(len(nb)),
        "new_building_by_year": by_year(nb),
        "all_active_by_year": by_year(act),
        "velocity_new_building": velocity(nb),
        "velocity_all_active": velocity(act),
        "units_field_new_building": {
            "rows": int(len(nb)),
            "numeric_positive": int(units_num.notna().sum()),
            "coverage_pct": round(float(units_num.notna().mean() * 100), 1),
            "share_of_numeric_equal_1_pct": round(float((units_num == 1).sum() / units_num.notna().sum() * 100), 1),
            "recorded_sum": int(units_num.sum()),
            "note": "UNITS is recorded on a minority of new-building permits and is 1 on nearly every recorded row; it does not count apartment units in multifamily buildings, so this brief counts permitted buildings, not units.",
        },
    }

    _nb = stats["permits"]["new_building_by_year"]
    _vel = stats["permits"]["velocity_new_building"]["median_days_by_year"]
    stats["permits_derived"] = {
        "new_building_change_2021_to_2025_pct": pct(_nb["2025"], _nb["2021"]),
        "new_building_change_2020_to_2025_pct": pct(_nb["2025"], _nb["2020"]),
        "velocity_median_ratio_2025_vs_2021": round(_vel["2025"] / _vel["2021"], 2),
        "note": "Derived from the permits section of this file; labeled derived in the brief.",
    }

    with open("stats.json", "w") as f:
        json.dump(stats, f, indent=1)
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
