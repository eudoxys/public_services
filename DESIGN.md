# eudoxys/public_services — package design (draft 3)

Status: design agreed, 2026-12-17 (open questions 1–7 of draft 1 resolved by
the maintainer as decisions 8–13). `eudoxys/loads` is changed only after this
package's code is finished. Draft 3, 2027-01-01: decision 14 (conveyance
plant capacity, issue #4).

## Purpose

`public_services` supplies county loads that `eudoxys/loads` is not expected to
find in residential, commercial, industrial, agricultural, and datacenter loads:
1. street lighting
2. traffic signals
3. drinking water
4. wastewater,
5. water conveyance pumping
6. electric transit
7. public buildings

The commercial building activities that `loads.commercial.Commercial` drops as
ComStock "no_match" floor area are not public services; the non-public ones
(CBECS service, other and vacant buildings, about 118 TWh/yr) are handled by
`loads.commercial` (decision 8). The public ones (public assembly, public order
and safety, religious worship) are public buildings and stay here.

Specifics:

- **Provides:** annual energy by county and category (`Annual`); hourly
  load of a county for any calendar year in `loads.commercial.Commercial`
  columns, with optional `loads`-sector and service-group columns
  (`PublicServices`); the curated county table and the state comparison with
  EIA and `loads`.
- **Excludes:** weather response (all shapes are schedules); data centers
  (planned elsewhere in `loads`); industrial, agricultural, residential and
  ComStock commercial loads (in `loads`); non-public "no_match" commercial
  floor area (in `loads.commercial`, decision 8); telecommunications,
  pipelines, airports, military bases, ports, EV charging, Amtrak (not
  quantified).
- **Coverage:** the 3,108 counties of the contiguous US and DC; annual
  energies on a 2018 basis, applied to any year.

## Decisions settled

Numbers are permanent: add `Nb` rows for related later decisions; edit a
reversed decision in place and note the date.

| # | Decision |
|---|---|
| 1 | The county is the unit, keyed by FIPS and named as `fips.Counties` names it, so `loads`' `state`/`county` arguments work unchanged. |
| 2 | Annual energies are a curated, checked-in table (`data/county_public_loads.csv`) built by `_build/build_county.py`; the package does no downloads at run time and needs no cache. |
| 3 | Each category is a national or project total allocated to counties by one documented key (`categories.CATEGORIES`); county values are allocations, not metered data. |
| 4 | Hourly shapes are deterministic schedules in local solar time, normalized to mean 1 so annual energy is preserved; street lighting follows computed sunset/sunrise. No weather response. |
| 5 | Edited 2026-12-17 (`year` added, decision 11): `PublicServices(state,county,year=2018,*,categories,collect,loadshape)` returns the 10 `Commercial` columns with everything in `elec_baseload_MW`; `collect` adds group columns, and a category may appear in several groups. |
| 6 | Edited 2026-12-17: the default categories are `PUBLIC`, every category in the package, including the wholesale conveyance pumping (decision 10). |
| 7 | `public_services` does not import `loads`; `loads` imports `public_services`, avoiding a dependency cycle. |
| 8 | The non-public commercial building activities outside ComStock (CBECS service, other, vacant) are handled by `loads.commercial`, not here. (Open question 2, 2026-12-17) |
| 9 | Building categories keep the schedules in `shapes.py`; no ComStock proxy shapes are imported from `loads`. (Open question 3, 2026-12-17) |
| 10 | `conveyance_wholesale` is in the default categories and so in `loads.Total`, because it is in EIA-930 balancing-authority demand; `RETAIL` lists the categories in EIA-861 retail sales for energy comparisons. (Open question 4, 2026-12-17) |
| 11 | `PublicServices` takes `year` (default 2018); shapes follow that year's calendar and sun; annual energies are the same in every year. (Open question 5, 2026-12-17) |
| 12 | `loads.Total` folds the load into its existing sectors by EIA sector: `elec_transportation_MW` gets `transit`; `elec_commercial_MW` gets every other category (water and wastewater included, though EIA reports part of them as industrial). `PublicServices.SECTORS` gives these two columns. No new `Total` column. (Open question 6, 2026-12-17) |
| 13 | The package version stays `0.0.0` for the initial development release. (Open question 7, 2026-12-17) |
| 14 | A conveyance pumping plant with a known capacity cannot pump more than that capacity (issue #4, 2027-01-01). `_build/plants.csv` has `capacity_MW` and `capacity_source`; `_build/build_county.py` writes `data/conveyance_plants.csv` (energy, capacity and source of each plant, read by `annual.plants`) and refuses a plant whose annual energy is more than its capacity × 8760 h. `PublicServices(...,capacity=True)` (default) puts each such plant's energy on the category shape and limits it with `shapes.limit`: the energy above the capacity in a month goes to that month's hours below it, in proportion to their headroom, so monthly and annual energy do not change; a month that cannot hold its energy passes the rest to the other months. Plants without a capacity keep the shape. Capacities: Mark Wilmer 300 MW (CAP, six 50 MW pumps); Bouse Hills + Little Harquahala 68 MW (computed from the USBR flow and lift, 85% efficiency). `capacity=False` gives the unlimited shape. |

## Conventions inherited from `eudoxys/loads`

- Data classes subclass `pd.DataFrame` and do their work in `__init__`;
  `makeargs` filters keyword arguments by `__init__.__annotations__`.
- Columns `{elec|nonelec}_{category}_MW`; `elec_total_MW = baseload +
  cooling + heating`; `elec_net_MW = elec_total_MW + elec_dg_MW`.
- Hourly, tz-aware UTC, hour-beginning index named `timestamp`; 2018 is the
  reference year.
- House style: no spaces after commas in calls; pdoc docstrings with dashed
  sections.

## Module layout

```
public_services/
  categories.py     CATEGORIES, PUBLIC, RETAIL, WHOLESALE, SECTORS
  annual.py         Annual(state=None,county=None); locate(state,county)
  shapes.py         loadshape(category,latitude,longitude,index); hourly_index(year=2018)
  public.py         PublicServices(state,county,year=2018,*,categories=None,collect=None,loadshape=None)
  cli.py            main(): public_services {annual,print} -S -C -Y -c -g -s -o
  data/             county_public_loads.csv, state_gap_coverage.csv (curated)
  _build/           build_county.py, build_gap.py, plants.csv
  # planned (in eudoxys/loads, once this code is finished)
  loads/total.py    Total adds PublicServices(...,collect=SECTORS) to
                    elec_commercial_MW and elec_transportation_MW
```

### Constructor and columns

| class | index | columns |
|---|---|---|
| `Annual` | `fips` | `ST`, `county`, `{category}_GWh` (GWh/yr) |
| `PublicServices` | `timestamp` (`year`) | `elec_{baseload,cooling,heating,total,dg,net}_MW`, `nonelec_{baseload,cooling,heating,total}_MW`; optional `elec_{commercial,transportation}_MW` (`SECTORS`) and `elec_{lighting,water,transit,publicbuildings}_MW` (`GROUPS`) |

## Sources

| output | primary source | fallback | anchor/reconciliation |
|---|---|---|---|
| street lighting | DOE 2020 LED Adoption Report (2018 roadway) | — | reported against EIA state gap |
| traffic signals | assumption (330k intersections × 3 MWh) | — | — |
| water supply, wastewater | EPRI/WRF 2013 national totals; USGS 2015 county keys | — | reported against EIA state gap |
| conveyance | CWC/DWR, USBR, CAP, MWD project totals | — | — |
| transit | FTA NTD 2023 by agency | — | EIA transportation sales (7.7 TWh, 2018) |
| public buildings | CBECS 2018 C13, C15 | — | — |
| state comparison | EIA retail sales + small-scale PV; `loads/wecc/county_mwh.csv` | — | reported, not forced |

## Method

See `public_services/__init__.py` (Method) and `_build/README.md`.
Differences from EIA are reported in `data/state_gap_coverage.csv`, never
forced.

## Outputs

### `data/county_public_loads.csv`

Key: `fips`. Columns and units in `public_services/data/README.md`.

### `data/state_gap_coverage.csv`

Key: `ST`. Columns in `public_services/data/README.md`.

## Files and formats

Plain CSV, UTF-8, checked in (406 kB and 1 kB).

## Dependencies and gaps in sibling packages

| need | status |
|---|---|
| county names | `fips.Counties` ✔ (build time only) |
| modeled county energy for the comparison | `loads/wecc/county_mwh.csv` ✔ for 13 states; none for the other 35 states + DC |
| folding into `loads.Total` (decision 12) | none; planned change to `loads/total.py` |
| non-public "no_match" floor area in `loads.commercial` (decision 8) | none; `loads` issue #17 |

## Known issues to handle

- Street lighting may be low by up to 2× (DOE 2015 LMC stock count implies
  ~55–63 TWh). Assumption; override with a different anchor in the build.
- Wastewater uses population, not CWNS plant flow; the EPA CWNS 2022 download
  service was unreachable when the table was built.
- `loads` is above EIA in CA (−58 TWh), SD and ID; adding these loads there
  widens the over-estimate.
- Including `conveyance_wholesale` in `elec_commercial_MW` (decisions 10, 12)
  puts up to 88% of a county's load (La Paz AZ) in a category that EIA-861
  retail sales do not contain; `loads` energy calibration against EIA retail
  sales must account for it.
- Years are mixed (2011–2023 inputs used as 2018); no growth with `year`.

## Open questions

None at this time.
