Build scripts
-------------

Scripts that regenerate the curated tables in `public_services/data/`. They
are maintenance tools, not part of the installed API. Downloads go to
`_build/.cache-inputs/` (gitignored); pass `--refresh` to download again.

Extra packages needed (not runtime dependencies):

	pip install openpyxl "fips @ git+https://github.com/eudoxys/fips"

## `build_county.py`

Writes `data/county_public_loads.csv` (about 10 s after downloads, ~25 MB of
downloads):

	python3 public_services/_build/build_county.py [--refresh]

Steps:

1. Counties: Census 2018 population estimates, CONUS + DC; names from
   `fips.Counties`; Census 2020 urban/rural population and gazetteer
   centroids.
2. Street lighting (29.6 TWh) by urban + 0.2 × rural population; traffic
   signals (1.0 TWh, assumption) by urban population.
3. Water supply (39.2 TWh) by public-supply population × state per-capita
   withdrawal (USGS 2015); wastewater (30.2 TWh) by public-supply population.
4. Bulk conveyance: `plants.csv` lists each pumping plant, its county (from
   the Census geocoder; Whitsett was corrected by hand to San Bernardino CA)
   and its share (lift in feet × typical flow fraction for SWP, CVP and CRA;
   percent of project energy for CAP). Project totals (GWh/yr): SWP 7,324,
   CVP 1,175, CRA 2,200, CAP 2,500. CVP is retail (WAPA); the others are
   wholesale.
5. Transit: NTD 2023 electric propulsion + battery kWh by agency, allocated
   to the counties of the agency's urbanized area in its own state (WMATA:
   the whole urbanized area) by urban land area × county urban density.
6. Public buildings (public assembly, public order and safety, religious
   worship): CBECS 2018 Table C15 by region; suppressed cells filled from
   Table C13 national totals by population; allocated by population. The
   non-public activities outside ComStock are left to `loads.commercial`
   (DESIGN.md decision 8).

The constants (national anchors, project totals, CBECS values) are at the top
of the script, each with its source.

## `build_gap.py`

Writes `data/state_gap_coverage.csv` from a clone of `eudoxys/loads`:

	python3 public_services/_build/build_gap.py ../loads [--refresh]

It reads `loads/wecc/county_mwh.csv` and `loads/wecc/eia_smallscale_pv.csv`
and downloads EIA state retail sales. Only the states with modeled county
energy in `loads` appear. The wholesale conveyance pumping is reported but
not subtracted from the gap, because it is outside retail sales.

## `plants.csv`

| Column | Description |
| ------ | ----------- |
| `project` | `SWP`, `CVP`, `CRA` or `CAP` |
| `plant` | pumping plant(s) |
| `lat`, `lon` | approximate location, degrees |
| `share` | relative weight within the project (see step 4) |
| `fips`, `county` | county containing the location |
| `capacity_MW` | pumping capacity, where known (DESIGN.md decision 14) |
| `capacity_source` | source of the capacity, or how it was computed |

`build_county.py` also writes `data/conveyance_plants.csv` from this file
(the plant energy, category and capacity); `--plants` writes only that file
and needs no downloads. It stops if a plant's energy is more than its
capacity for a full year.
