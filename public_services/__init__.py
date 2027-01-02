"""County-level public-service electric loads for the eudoxys loads package

Syntax
------

    public_services COMMAND [-h] [--version] [-S STATE] [-C COUNTY] [-Y YEAR]
        [-c CATEGORIES] [-g] [-s] [-o OUTPUT] [-d] [-w]

Positional arguments
--------------------

  - `COMMAND`: `annual` prints the annual energy (GWh/yr) of each category by
    county; `print` prints the hourly load (MW) of one county

Optional arguments
------------------

  - `-C|--county COUNTY`: county name as `fips.Counties` spells it (e.g.
    `Alameda`, `Baltimore City`) or its 5-digit FIPS code

  - `-c|--categories CATEGORIES`: comma-separated categories and/or lists
    (`public`, `retail`, `wholesale`, `all`); default `public` (every
    category)

  - `-d|--debug`: enable debug logging and traceback on exceptions

  - `-g|--groups`: add the `PublicServices.GROUPS` columns (`print` only)

  - `-h|--help`: show this help message and exit

  - `-o|--output OUTPUT`: write CSV to this file instead of printing

  - `-S|--state STATE`: two-letter state code

  - `-s|--sectors`: add the `PublicServices.SECTORS` columns (`print` only)

  - `--version`: show the package version and exit

  - `-w|--warning`: enable warning messages from python

  - `-Y|--year YEAR`: calendar year of the hourly index (`print` only;
    default 2018)

Description
-----------

`public_services` supplies the public-service loads that the
[`loads`](https://www.eudoxys.com/loads) package does not model: street
lighting, traffic signals, drinking water, wastewater, water conveyance
pumping, electric transit, and public buildings. It covers the 3,108 counties
of the contiguous US and DC, with annual energies on the `loads` 2018 basis.

Given a state, a county and a year, `public_services.public.PublicServices`
returns a frame that is expected to satisfy:

  1. **Shape.** One row per hour of the year (8760, or 8784 in leap years),
     tz-aware UTC, hour beginning, index named `timestamp`, with the columns
     of `loads.commercial.Commercial`
     (`elec_{baseload,cooling,heating,total,dg,net}_MW`,
     `nonelec_{baseload,cooling,heating,total}_MW`), plus one `{name}_MW`
     column per `collect` group.

  2. **Energy.** The sum of `elec_total_MW` over the year (MWh) equals the
     sum of the included categories' annual energies in
     `public_services.annual.Annual` (GWh × 1000), up to rounding to 4
     decimals per hour, in every year.

  3. **Invariants.** All values are nonnegative;
     `elec_total_MW = elec_baseload_MW + elec_cooling_MW + elec_heating_MW`
     with cooling and heating zero; `elec_net_MW = elec_total_MW`
     (`elec_dg_MW = 0`); `nonelec_` columns are zero; with
     `collect=PublicServices.SECTORS`, `elec_commercial_MW +
     elec_transportation_MW = elec_total_MW`.

  4. **Repeatability.** Results depend only on the checked-in data and the
     arguments (no downloads, no randomness).

`public_services.annual.Annual` returns the annual energy (GWh/yr) of each
category for every county, a state, or one county.

**Use in `loads`.** `loads.Total` is to fold `PublicServices` into its
existing sectors by EIA sector: `elec_commercial_MW` (every category except
transit) and `elec_transportation_MW` (transit), using
`collect=PublicServices.SECTORS`. The wholesale conveyance pumping is included
(it is in EIA-930 balancing-authority demand), so the commercial sector of
the few counties with SWP, CAP or Colorado River Aqueduct pumping plants then
exceeds what EIA-861 retail sales would show.

What the data shows
-------------------

The checked-in county table was built with the method below and compared
with EIA retail sales and the county energy modeled by `loads`.

**National totals.** The categories total 255.7 TWh/yr in the contiguous US
(2018 basis): 243.7 TWh served at retail (6.3% of EIA 2018 retail sales,
3,844 TWh) and 12.0 TWh of bulk water conveyance pumping bought at wholesale
(State Water Project, Central Arizona Project, Colorado River Aqueduct),
which is outside EIA-861 retail sales.

**Categories.**

| Category | US TWh/yr | `loads` sector | Hourly shape | In retail sales | Source | County key |
| --- | --- | --- | --- | --- | --- | --- |
| `streetlight` | 29.6 | commercial | dusk to dawn (sun below horizon) | yes | DOE 2020 LED Adoption Report (roadway, 2018) | urban pop. + 0.2 × rural pop. |
| `traffic_signal` | 1.0 | commercial | flat | yes | assumption: ~330k intersections × ~3 MWh | urban population |
| `water_supply` | 39.2 | commercial | morning and evening peaks, summer high | yes | EPRI/WRF 2013 | population served × state per-capita withdrawal (USGS 2015) |
| `wastewater` | 30.2 | commercial | late-morning influent peak | yes | EPRI/WRF 2013 | public-supply population (USGS 2015) |
| `conveyance_retail` | 1.2 | commercial | off-peak, summer high | yes (WAPA) | USBR CVP project-use forecast | pumping-plant location |
| `conveyance_wholesale` | 12.0 | commercial | off-peak, summer high | no | CWC/DWR 2019 (SWP 7.3), CAP (2.5), MWD (CRA 2.2) | pumping-plant location × lift |
| `transit` | 6.1 | transportation | weekday commute peaks | yes | FTA NTD 2023, by agency | agency urbanized area, in-state counties |
| `public_assembly` | 88.0 | commercial | daytime and evening occupancy | yes | CBECS 2018 C13, C15 | region total by population |
| `public_order_safety` | 21.4 | commercial | 24-hour, daytime high | yes | CBECS 2018 | region total by population |
| `religious_worship` | 27.0 | commercial | Sunday-morning peak | yes | CBECS 2018 | region total by population |

EIA reports water and wastewater sales partly as industrial; `loads` folds
them into commercial (DESIGN.md decision 12). The CBECS activities are those
whose floor area `loads.commercial.Commercial` drops as ComStock "no_match"
floor area. The non-public activities in that floor area (service, other and
vacant buildings, about 118 TWh/yr nationally by CBECS 2018) are left to
`loads.commercial` and are not in this package.

**Gap against EIA in the states `loads` has modeled.** `loads` has 2018
county energy (`loads/wecc/county_mwh.csv`) for the 734 counties of AZ CA CO
ID MT NM NV OR SD TX UT WA WY. Gross use is EIA retail sales plus
behind-the-meter PV; the gap is gross use minus the model; "still missing" is
the gap minus the retail-served categories here
(`data/state_gap_coverage.csv`, built by `_build/build_gap.py`).

| State | Gross use (TWh) | Model (TWh) | Gap (TWh) | Public services, retail (TWh) | Share of gap | Still missing (TWh) | Wholesale conveyance (TWh) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TX | 425.1 | 368.3 | 56.8 | 23.9 | 42% | 32.8 | 0.0 |
| WY | 16.9 | 8.6 | 8.3 | 0.4 | 4% | 7.9 | 0.0 |
| NV | 38.3 | 30.6 | 7.7 | 2.1 | 27% | 5.6 | 0.0 |
| AZ | 80.6 | 69.8 | 10.8 | 4.8 | 44% | 6.0 | 2.5 |
| WA | 90.2 | 80.8 | 9.3 | 4.6 | 49% | 4.8 | 0.0 |
| NM | 24.3 | 20.1 | 4.2 | 1.3 | 30% | 2.9 | 0.0 |
| MT | 14.9 | 12.9 | 2.0 | 0.6 | 32% | 1.3 | 0.0 |
| UT | 31.6 | 28.3 | 3.3 | 2.3 | 68% | 1.1 | 0.0 |
| CO | 57.0 | 51.8 | 5.2 | 3.8 | 72% | 1.4 | 0.0 |
| OR | 49.5 | 46.2 | 3.3 | 2.6 | 80% | 0.7 | 0.0 |
| ID | 23.8 | 25.0 | −1.2 | 1.1 | model above EIA | − | 0.0 |
| SD | 12.9 | 16.4 | −3.6 | 0.6 | model above EIA | − | 0.0 |
| CA | 268.1 | 326.2 | −58.1 | 27.0 | model above EIA | − | 9.5 |

  - In the 10 states where `loads` is below EIA, the gap is 110.8 TWh
    (13.4% of 828 TWh). Retail-served public services cover 46.2 TWh of it
    (42%). Still missing: 64.6 TWh (7.8% of gross use). The commercial
    activities left to `loads.commercial` would cover about 17.8 TWh of
    that; the rest is mostly in TX and WY, and WY's residual is most likely
    industrial (mining, trona, oil and gas).

  - In CA, SD and ID `loads` is already above EIA, so adding these
    categories there widens an existing over-estimate.

  - In the modeled counties, the categories here are a median 4.3% of the
    county total (`loads` model + these categories; interquartile range
    2.9–6.1%). Wholesale pumping makes them 88% of La Paz County AZ (CAP),
    46% of Kern County CA (SWP) and 24% of Merced County CA (SWP and CVP).

  - The other 35 states and DC have county estimates of every category but
    no gap figure, because `loads` has no modeled county energy for them
    yet.

**Method.** Each category is a national (or project) total spread over
counties with one allocation key (table above):

  1. Counties are the Census 2018 population-estimate counties of the
     contiguous US and DC, named as `fips.Counties` names them; urban and
     rural population are from the Census 2020 county file; centroids are
     the Census 2020 gazetteer internal points.

  2. Street lighting: DOE puts 2018 roadway lighting at 282 TBtu of source
     energy and converts 93.3 TBtu to 9.8 TWh of site energy, so 282 TBtu is
     29.6 TWh.

  3. Water supply and wastewater: EPRI/WRF (2013) national totals. Water is
     placed where it is used, by population served × the state's per-capita
     public-supply withdrawal (about 2,750 kWh per million gallons on
     average); withdrawal-county weights would put e.g. Houston's Lake
     Livingston intake in Polk County TX.

  4. Bulk conveyance: project totals split over pumping plants by lift ×
     typical flow share (`_build/plants.csv`, plant counties from the Census
     geocoder). CVP project use is retail (WAPA); SWP, CAP and CRA are
     wholesale. A plant with a known capacity (`data/conveyance_plants.csv`;
     Mark Wilmer 300 MW, Bouse Hills + Little Harquahala 68 MW) is limited
     to it hour by hour, with its monthly energy kept (`shapes.limit`,
     DESIGN.md decision 14).

  5. Transit: NTD 2023 electric propulsion and battery kWh by agency, spread
     over the counties of the agency's primary urbanized area within its own
     state by estimated urban population (WMATA over the whole Washington
     urbanized area).

  6. Public buildings: CBECS 2018 electricity by principal activity and
     census region (Table C15); suppressed cells are filled from the national
     total (Table C13) by population; each region's total goes to its
     counties by population.

  7. Hourly shapes (`public_services.shapes`) are schedules in local solar
     time on the requested year's calendar; street lighting follows computed
     sunset and sunrise.

What is not promised
--------------------

  - County values are allocations of national or project totals, not metered
    county data; county-level accuracy is untested.

  - Annual energies do not change with `year`: there is no growth or
    efficiency trend (e.g. LED street-light conversion after 2018).

  - Street lighting is the least certain category: the 2015 DOE Lighting
    Market Characterization stock count (48.2 million roadway luminaires,
    63 TWh) implies up to about twice the 29.6 TWh used.

  - Years are mixed (CBECS 2018, DOE 2018, EPRI ~2011, USGS 2015, NTD 2023,
    SWP 2019 planning value); all are used as 2018 stand-ins.

  - Wastewater is allocated by population, not plant flow and treatment
    level (the EPA 2022 Clean Watersheds Needs Survey would supply those).

  - Shapes other than street lighting are assumed schedules, and no category
    responds to weather.

  - Only two conveyance plants have a capacity (the CAP plants in La Paz
    AZ); the others are not limited. The CAP split over plants (`share`)
    puts 80% of the project's energy at Mark Wilmer, which then runs near
    its capacity in summer.

  - Not quantified: telecommunications sites, oil and gas pipeline pumping
    and compression, airports, military bases, ports, residential EV charging,
    Amtrak traction, and conveyance projects outside CA and AZ.

Data
----

  - `{category}_GWh`: annual energy of a category in a county, GWh/yr, 2018
    basis (`Annual`).

  - `elec_baseload_MW`, `elec_total_MW`, `elec_net_MW`: hourly load of the
    included categories, MW, nonnegative (`PublicServices`).

  - `elec_cooling_MW`, `elec_heating_MW`, `elec_dg_MW`, `nonelec_*_MW`:
    always 0 MW, present for compatibility with `loads`.

  - `elec_commercial_MW`, `elec_transportation_MW`: hourly load by `loads`
    sector, MW (`collect=PublicServices.SECTORS`).

  - `elec_{group}_MW`: hourly load of a service group, MW
    (`collect=PublicServices.GROUPS`).

```mermaid
flowchart LR
    census[(Census)] --> build[_build/build_county.py]
    usgs[(USGS 2015)] --> build
    ntd[(FTA NTD)] --> build
    anchors[(DOE, EPRI, CBECS, project totals)] --> build
    build --> table[(data/county_public_loads.csv)]
    table --> Annual
    table --> PublicServices
    shapes[shapes.loadshape] --> PublicServices
    PublicServices -->|"SECTORS (planned)"| loads[loads.Total commercial and transportation]
    table --> gap[_build/build_gap.py]
    eia[(EIA retail, loads county_mwh)] --> gap
    gap --> coverage[(data/state_gap_coverage.csv)]
```

Citation
--------

To cite this dataset or package use the following:

  - Chassin, David P., "County-level public-service electric loads for the
    eudoxys loads package" (2026). URL:
    https://www.eudoxys.com/public_services.
"""

try:
    import importlib.metadata
    __version__ = importlib.metadata.version("public_services")
except Exception: # pylint: disable=broad-exception-caught
    __version__ = "dev"

# re-export the public API
from public_services.categories import CATEGORIES, PUBLIC, RETAIL, WHOLESALE, SECTORS
from public_services.annual import Annual
from public_services.public import PublicServices
from public_services.cli import main
