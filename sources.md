# Sources - Denver Rents and Permits brief, 2026-12-02

Three public sources. Every figure in the brief traces to one row of this table; derived figures are labeled derived in the brief.

## 1. Zillow ZORI (rent levels and movement)
Zillow Observed Rent Index, metro files, pulled 2026-12-02 from files.zillowstatic.com:
- Multifamily, smoothed: Metro_zori_uc_mfr_sm_month.csv (data/zori_mfr_raw.csv; sha256 in data/pull_log.json)
- All homes (single-family + condo + multifamily), smoothed: Metro_zori_uc_sfrcondomfr_sm_month.csv (data/zori_allhomes_raw.csv)
Denver row: RegionID 394530, "Denver, CO", RegionType msa. National row: RegionType country. Months January 2015 to October 2026 (142 months, contiguous, verified in the audit).

| Figure in brief | Basis |
|---|---|
| Denver multifamily $1,741.40, US $1,744.03, Oct 2026; Denver 0.15% below US | ZORI mfr, 2026-10 column |
| Denver nominal YoY -0.25%; US +2.49% (Oct 2025 to Oct 2026) | ZORI mfr, 2025-10 and 2026-10 columns |
| All-homes level: Denver 1.51% below US, Oct 2026; nominal YoY Denver +0.57% | ZORI all-homes |
| Nominal peak Jul 2024, $1,854.97; Oct 2016 nominal $1,389.98 | ZORI mfr |

## 2. BLS CPI-U (inflation adjustment)
CPI for All Urban Consumers, all items, U.S. city average, not seasonally adjusted, series CUUR0000SA0, via the BLS public API v2, pulled 2026-12-02 (data/cpi_u_raw.csv). 141 of 142 months present; October 2025 was not published by BLS (the API returns "-" for it) and is never imputed.

| Figure in brief | Basis |
|---|---|
| Real 1-year change, Sep 2026: Denver -4.60%, US -1.48% | ZORI mfr deflated by CPI 2025-09 (324.800) and 2026-09 (336.940) |
| Real 4-year change, Oct 2026: Denver -15.22%, US -5.03%; all-homes Denver -10.63%, US -2.24% | Deflated by CPI 2022-10 (298.012) and 2026-10 (337.511) |
| Real 4-year change on Q3 averages: Denver -15.45% | Quarterly means of deflated ZORI mfr, Q3 2022 vs Q3 2026 |
| Real 10-year change, Oct 2026: Denver -10.27%, US +3.81%; all-homes Denver -1.65% | Deflated by CPI 2016-10 (241.729) and 2026-10 |
| Oct 2026 rent in Oct 2016 dollars: $1,247.21; real peak Sep 2021 ($1,512.75 in Oct 2016 dollars); $265.54/month below peak (derived) | Deflated ZORI mfr series, rescaled by CPI 2016-10 |

## 3. Denver residential construction permits (supply side)
City and County of Denver, ODC_DEV_RESIDENTIALCONSTPERMIT_P (ArcGIS), read from the Machine Readable locality stack permits layer, snapshot 2026-12-01 (layer sha256 and provenance in data/pull_log.json; extract at data/permits_extract.csv). Layer total 80,182 records; brief window: DATE_ISSUED January 1, 2020 to November 29, 2026 (the last issue date in the snapshot). The layer's own in_brief_window flag marks the earlier briefs' window (to October 12, 2026; 31,200 records); the audit prints both counts.

| Figure in brief | Basis |
|---|---|
| 31,643 in window; 31,442 active; 201 cancelled | Layer flags (active) on window rows |
| New-building permits by year (1,934 / 2,343 / 2,002 / 1,887 / 1,330 / 1,309 / 876 partial) | is_new_building and active, grouped by issue year |
| All active permits by year (5,680 in 2021; 3,877 in 2025; 3,831 in 2024) | active, grouped by issue year |
| Median received-to-issued days by year (63 / 48 / 102 / 162 / 195 / 135 / 215.5 partial); within-30-days shares (41.4% in 2021; 16.8% in 2025) | DATE_RECEIVED to DATE_ISSUED, whole days, grouped by year of issuance; alignment cluster (within two days below zero) counted as 0; one record at minus 93 days excluded (audit) |
| 2026 issued new-building permits by year received (339 in 2026; 308 in 2025; 168 in 2023; 53 in 2024; 8 in 2022) | DATE_RECEIVED year on the 876 permits issued in 2026 |
| UNITS: 55.6% coverage on new-building rows (6,498 of 11,681); 99.4% of recorded values are 1; recorded sum 6,678 | UNITS field, numeric-positive parse |
| Denver nominal multifamily four-year change -3.98% (derived) | ZORI mfr, 2022-10 and 2026-10 columns, no deflator |

## Claims under test (not data sources)
- Mayor Mike Johnston, @denversmayor, post and follow-up of December 2, 2026: rents down due to streamlined permitting and added supply; inflation-adjusted metro rents equivalent to a decade ago.
- Denver Post, Aldo Svaldi, December 2, 2026, "Apartment rents fall in metro Denver, defying a rise nationally": real rents 4.3 percent below four years ago; 9.4 percent below the national average. These figures are quoted as published with the story and as carried in the mayor's follow-up post the same day. The story's underlying survey (Apartment Association of Metro Denver) is not fully public; ZORI is the public proxy and every comparison in the brief is labeled with the measure used.

No figure is taken from any other publication.
