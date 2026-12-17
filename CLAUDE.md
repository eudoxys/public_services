# CLAUDE.md

Guidance for Claude when working in the `eudoxys/public_services` repository.
General Eudoxys package conventions are in the `eudoxys-package` skill; this
file records only what is specific to this package.

## What this is

`public_services` is a Python 3.12 package (alpha) that supplies county-level
loads that `eudoxys/loads` does not model: street lighting, traffic signals,
drinking water, wastewater, water conveyance pumping, electric transit, public
buildings, and commercial building activities outside ComStock. Input is a
checked-in county table of annual energy (GWh/yr, 2018 basis); outputs are
`Annual` (energy by county and category) and `PublicServices` (hourly 2018 MW
in `loads.commercial.Commercial` columns).

- Docs site: https://www.eudoxys.com/public_services (pdoc from docstrings)
- Maintainer: David P. Chassin
- CLI entry point: `public_services` -> `public_services.cli:main`

## Where things are

- `MANIFEST.md`: map of every file, a task index, and what not to read.
  Read it first instead of listing folders.
- `DESIGN.md`: design draft, numbered decisions (proposed), planned modules
  and open questions. Follow its decisions; ask before departing from one.
- `public_services/__init__.py`: what the data contains, the category
  table, the comparison with EIA and `loads`, and the method.

Sibling Eudoxys dependencies: none at run time. `fips` is used by
`_build/build_county.py` to name counties as `loads` expects. Do not import
`loads` here (`DESIGN.md` decision 7): `loads` will import this package.

## Core conventions

- Data classes subclass `pd.DataFrame` and do their work in `__init__`, with a
  `makeargs` classmethod, as in `loads`.
- No downloads and no cache at run time: everything comes from
  `public_services/data/`, which ships as package data.
- Columns `{category}_GWh` (annual) and `elec_*_MW`/`nonelec_*_MW` (hourly);
  `PublicServices` keeps all 10 `Commercial` columns, puts everything in
  `elec_baseload_MW`, and leaves cooling, heating, DG and `nonelec_` at 0.
- Hourly index: tz-aware UTC, hour beginning, named `timestamp`, 2018.
- Shapes have mean 1 over the index, so annual energy is preserved exactly
  (before rounding to 4 decimals per hour).
- County arguments: `state` two-letter code, `county` as `fips.Counties`
  spells it (no "County"; independent cities end in "City") or the FIPS code.

## Style

Same house style as `loads`: 4-space indent, no spaces after commas in calls
(`f(a,b,c=1)`), pdoc docstrings with dashed-underline sections.

## Build, test, docs

```bash
python3.12 -m venv .venv && . .venv/bin/activate
pip install --upgrade pip && pip install -e . pytest
pytest
make docs
```

All tests are fast (under a second) and offline. Rebuilding the data needs
network access to Census, USGS (ScienceBase), DOT and EIA sites; see
`public_services/_build/README.md`.

## Known rough edges (don't "fix" silently; mention or ask)

- Street lighting (29.6 TWh) may be low by up to 2×; see `DESIGN.md`.
- Wastewater is allocated by population (EPA CWNS 2022 was unreachable).
- Shapes other than street lighting are assumed schedules.
- `data/state_gap_coverage.csv` covers only the 13 states `loads` has modeled.
- `.github/workflows/approved-issue*.yaml` and `assign-issues.yaml` come from
  the `eudoxys-package` skill templates unchanged.

## Working rules

- Don't commit `_build/.cache-inputs/` (gitignored) or other downloads.
- `data/*.csv` are curated; regenerate only with `_build/` scripts and update
  `data/README.md` and the numbers in `public_services/__init__.py`.
- When a public signature, column or category changes, update the module
  docstring example, `__init__.py`, `README.md` and `DESIGN.md`.
- Update `MANIFEST.md` when adding, moving, or deleting files.
- Conventional small test case: Alameda CA (`06001`).
- Don't change `eudoxys/loads` until `DESIGN.md` is settled.
