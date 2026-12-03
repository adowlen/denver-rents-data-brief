"""Charts for the Denver rents brief. Data-drawn only, brand palette
(dark charcoal, amber, teal). All figures from the same sources as
build_stats.py; real figures deflate nominal ZORI by same-month CPI-U.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

CHARCOAL = "#23272e"
AMBER = "#d97706"
TEAL = "#0f766e"
GREY = "#6b7280"


def zori(path):
    df = pd.read_csv(path)
    cols = [c for c in df.columns if c[0].isdigit()]
    den = df[(df["RegionID"] == 394530) & (df["RegionType"] == "msa")].iloc[0]
    us = df[df["RegionType"] == "country"].iloc[0]
    idx = pd.PeriodIndex([c[:7] for c in cols], freq="M").to_timestamp(how="end")
    return (pd.Series(pd.to_numeric(den[cols]).values, index=idx),
            pd.Series(pd.to_numeric(us[cols]).values, index=idx))


def main():
    stats = json.load(open("stats.json"))
    cpi_df = pd.read_csv("data/cpi_u_raw.csv")
    cpi = pd.Series(cpi_df["cpi_u"].values,
                    index=pd.PeriodIndex([f"{int(y)}-{int(m):02d}" for y, m in zip(cpi_df["year"], cpi_df["month"])], freq="M").to_timestamp(how="end"))
    den, us = zori("data/zori_mfr_raw.csv")
    real_den = den / cpi * 100
    real_us = us / cpi * 100
    sel = real_den.index.to_period("M") == pd.Period("2016-10")
    base = float(real_den[sel].iloc[0])
    base_us = float(real_us[sel].iloc[0])

    # 1. Real rent index, Oct 2016 = 100
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.plot(real_den.index, real_den / base * 100, color=TEAL, lw=2, label="Denver metro")
    ax.plot(real_us.index, real_us / base_us * 100, color=AMBER, lw=2, label="United States")
    ax.axhline(100, color=GREY, lw=0.8, ls="--")
    ax.set_title("Inflation-adjusted multifamily rent index (Oct 2016 = 100)\nZillow ZORI deflated by BLS CPI-U, Jan 2015 to Oct 2026", color=CHARCOAL, fontsize=11)
    ax.set_ylabel("Index")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig("charts/chart_real_rent_index.png", dpi=150)
    plt.close(fig)

    # 2. Nominal levels
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.plot(den.index, den, color=TEAL, lw=2, label="Denver metro")
    ax.plot(us.index, us, color=AMBER, lw=2, label="United States")
    ax.set_title("Typical multifamily rent, nominal dollars (Zillow ZORI, smoothed)\nJan 2015 to Oct 2026", color=CHARCOAL, fontsize=11)
    ax.set_ylabel("Dollars per month")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig("charts/chart_nominal_levels.png", dpi=150)
    plt.close(fig)

    # 3. New-building permits by year
    nb = stats["permits"]["new_building_by_year"]
    years = list(nb.keys())
    vals = [nb[y] for y in years]
    colors = [TEAL] * (len(years) - 1) + [GREY]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.bar(years, vals, color=colors)
    for x, v in zip(years, vals):
        ax.text(x, v + 40, f"{v:,}", ha="center", fontsize=9, color=CHARCOAL)
    ax.set_title("Denver new-building residential permits issued, by year\nActive permits, Denver residential construction permit records; 2026 is partial (Jan 1 to Nov 29)", color=CHARCOAL, fontsize=11)
    ax.set_ylabel("Permits")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig("charts/chart_new_building_permits.png", dpi=150)
    plt.close(fig)

    # 4. Permit velocity
    vel = stats["permits"]["velocity_new_building"]["median_days_by_year"]
    years = list(vel.keys())
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.plot(years, [vel[y] for y in years], color=AMBER, lw=2, marker="o")
    for x, y in zip(years, years):
        ax.text(x, vel[y] + 8, f"{vel[y]:.0f}", ha="center", fontsize=9, color=CHARCOAL)
    ax.set_title("Median days from application received to permit issued, new-building permits\nDenver residential construction permit records; 2026 is partial (issued Jan 1 to Nov 29)", color=CHARCOAL, fontsize=11)
    ax.set_ylabel("Median days")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig("charts/chart_permit_velocity.png", dpi=150)
    plt.close(fig)

    print("charts written")


if __name__ == "__main__":
    main()
