# Denver Rents and Permits - a Machine Readable data brief (2026-12-02)

A data check of Denver Mayor Mike Johnston's December 2, 2026 claim that metro Denver rents are down because permitting was streamlined and more housing was built, and that inflation-adjusted metro rents equal what renters paid a decade ago. Rents are tested with Zillow's ZORI index deflated by the BLS Consumer Price Index; the supply claim is tested against the City and County of Denver's residential permit records. Headline results: real multifamily rent is down 15.2 percent in four years (against the Denver Post's reported 4.3 percent), the decade comparison splits by series (multifamily 10.3 percent below a decade ago; all-homes 1.7 percent below), new-building permits fell 44.1 percent from 2021 to 2025, and median permit processing time nearly tripled over the same span.

## Contents
- `brief-draft.md` - the brief.
- `sources.md` - every figure traced to its source and basis.
- `stats.json` - all computed figures the brief prints.
- `verification.md` - audit, independent-verification, adversarial-review, and story-gate record.
- `reviewer-notes.md` - thesis, exception flags, challenge list, and surprises.
- `social-drafts.md` - held social copy.
- `hero-headline.txt`, `hero.png`, `hero_source/` - the headline and hero image.
- `charts/` - the four charts.
- `data/` - the raw pulls (ZORI multifamily and all-homes CSVs, CPI-U CSV, permit extract), the pull log with hashes and provenance, the audit output, and the independent-verification output.
- `code/` - `pull_data.py` (ZORI and CPI downloads), `extract_permits.py` (permits layer extract), `audit.py` (pre-flight audit), `build_stats.py` (all printed figures), `verify_independent.py` (stdlib-only re-derivation), `charts.py`, `hero_composite.py`.

## Dependencies
- `pull_data.py`: requests, pandas.
- `extract_permits.py`: pandas, pyarrow (reads the locality stack parquet layer).
- `audit.py`: pandas, numpy.
- `build_stats.py`: pandas, numpy.
- `verify_independent.py`: Python standard library only.
- `charts.py`: matplotlib.
- `hero_composite.py`: Pillow.

Reproduce: `python3 code/pull_data.py && python3 code/extract_permits.py && python3 code/audit.py && python3 code/build_stats.py && python3 code/verify_independent.py && python3 code/charts.py`

## License
CC BY 4.0. Suggested citation: Machine Readable, "Denver rents and permits" (2026-12-02), https://github.com/adowlen/denver-rents-data-brief

Part of the Machine Readable locality data brief series: https://adowlen.github.io/machine-readable/
