# eudoxys/public_services — package design (draft 1)

Status: draft, 2026-12-17. Proposed with the first implementation for the
maintainer's review; the decisions below are proposals until confirmed.
`eudoxys/loads` is not changed until this design is settled and the code is
finished.

## Purpose

`public_services` supplies county loads that `eudoxys/loads` is not expected to 
model in residential, commercial with known floor areas, industrial, agricultural, and datacenters:
1. public services (street lighting, traffic signals, drinking water, wastewater,
  water conveyance pumping, electric transit, public buildings), and
2. commercial building activities that `loads.commercial.Commercial` drops as
  ComStock "no_match" floor area.

Specifics:

- **Provides:** annual energy by county and category (`Annual`); hourly
  2018 load of a county in `loads.commercial.Commercial` columns
  (`PublicServices`); the curated county table and the state comparison with
  EIA and `loads`.
- **Excludes:** weather response (all shapes are schedules); data centers
  (planned elsewhere in `loads`); industrial, agricultural, residential and
  ComStock commercial loads (in `loads`); telecommunications, pipelines,
  airports, military bases, ports, EV charging, Amtrak (not quantified).
- **Coverage:** the 3,108 counties of the contiguous US and DC; 2018 basis.

## Decisions settled

Numbers are permanent: add `Nb` rows for related later decisions; edit a
reversed decision in place and note the date.

| # | Decision |
|---|---|
| 1 | The county is the unit, keyed by FIPS and named as `fips.Counties` names it, so `loads`' `state`/`county` arguments work unchanged. (proposed) |
| 2 | Annual energies are a curated, checked-in table (`data/county_public_loads.csv`) built by `_build/build_county.py`; the package does no downloads at run time and needs no cache. (proposed) |
| 3 | Each category is a national or project total allocated to counties by one documented key (`categories.CATEGORIES`); county values are allocations, not metered data. (proposed) |
| 4 | Hourly shapes are deterministic schedules in local solar time, normalized to mean 1 so annual energy is preserved; street lighting follows computed sunset/sunrise. No weather response. (proposed) |
| 5 | `PublicServices(state,county,*,categories,collect,loadshape)` returns the 10 `Commercial` columns on the 2018 index with everything in `elec_baseload_MW`; `collect` adds group columns. (proposed) |
| 6 | The default categories are the retail-served public services (`PUBLIC`); `COMMERCIAL_GAP` and `WHOLESALE` are opt-in, because wholesale loads are outside EIA retail sales and the commercial gap is not a public service. (proposed) |
| 7 | `public_services` does not import `loads`; `loads` will import `public_services` (planned), avoiding a dependency cycle. (proposed) |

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
  categories.py     CATEGORIES, PUBLIC, COMMERCIAL_GAP, WHOLESALE
  annual.py         Annual(state=None,county=None); locate(state,county)
  shapes.py         loadshape(category,latitude,longitude,index); hourly_index(year=2018)
  public.py         PublicServices(state,county,*,categories=None,collect=None,loadshape=None)
  cli.py            main(): public_services {annual,print} -S -C -c -g -o
  data/             county_public_loads.csv, state_gap_coverage.csv (curated)
  _build/           build_county.py, build_gap.py, plants.csv
  # planned (in eudoxys/loads, after this design is settled)
  loads/public.py   loads sector wrapper; Total gains elec_public_MW
```

### Constructor and columns

| class | index | columns |
|---|---|---|
| `Annual` | `fips` | `ST`, `county`, `{category}_GWh` (GWh/yr) |
| `PublicServices` | `timestamp` (2018) | `elec_{baseload,cooling,heating,total,dg,net}_MW`, `nonelec_{baseload,cooling,heating,total}_MW`, optional `{group}_MW` |

## Sources

| output | primary source | fallback | anchor/reconciliation |
|---|---|---|---|
| street lighting | DOE 2020 LED Adoption Report (2018 roadway) | — | reported against EIA state gap |
| traffic signals | assumption (330k intersections × 3 MWh) | — | — |
| water supply, wastewater | EPRI/WRF 2013 national totals; USGS 2015 county keys | — | reported against EIA state gap |
| conveyance | CWC/DWR, USBR, CAP, MWD project totals | — | — |
| transit | FTA NTD 2023 by agency | — | EIA transportation sales (7.7 TWh, 2018) |
| buildings | CBECS 2018 C13, C15 | — | — |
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

Plain CSV, UTF-8, checked in (483 kB and 1 kB).

## Dependencies and gaps in sibling packages

| need | status |
|---|---|
| county names | `fips.Counties` ✔ (build time only) |
| modeled county energy for the comparison | `loads/wecc/county_mwh.csv` ✔ for 13 states; none for the other 35 states + DC |
| a `public` sector in `loads.Total` | none; planned after this design is settled |

## Known issues to handle

- Street lighting may be low by up to 2× (DOE 2015 LMC stock count implies
  ~55–63 TWh). Assumption; override with a different anchor in the build.
- Wastewater uses population, not CWNS plant flow; the EPA CWNS 2022 download
  service was unreachable when the table was built.
- `loads` is above EIA in CA (−58 TWh), SD and ID; adding these loads there
  widens the over-estimate.
- Years are mixed (2011–2023 inputs used as 2018).

## Open questions

1. **Default categories.** Should `PublicServices` default to `PUBLIC` only
   (proposed), or to all retail-served categories (`PUBLIC + COMMERCIAL_GAP`)?
2. **Where the commercial gap belongs.** Keep `service`, `other_bldg` and
   `vacant` here, or move them into `loads.commercial` (e.g. by scaling
   ComStock proxies over the "no_match" floor area, issue #17 of `loads`)?
3. **Building shapes.** Keep schedules, or use ComStock proxy shapes from
   `loads` (which would reverse decision 7 or need a shape table checked in
   here)?
4. **Wholesale loads in `loads`.** Add `conveyance_wholesale` to `Total`
   (it is in EIA-930 demand, so it matters for `Calibrate` peaks) or keep it
   out (it is outside the EIA retail energy targets)?
5. **Year argument.** Add `year` to `PublicServices` (shapes are
   calendar-based), or keep the 2018 index like `Commercial`?
6. **Name in `loads.Total`.** `elec_public_MW` as a new sector column, or
   fold it into `elec_commercial_MW` and `elec_transportation_MW` by EIA
   sector?
7. **Version.** `0.1.0` for the first epm-visible release?
