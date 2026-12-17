"""County-level public-service electric loads for the eudoxys loads package

Syntax
------

    public_services COMMAND [-h] [--version] [-S STATE] [-C COUNTY]
        [-c CATEGORIES] [-g] [-o OUTPUT] [-d] [-w]

Positional arguments
--------------------

  - `COMMAND`: `annual` prints the annual energy (GWh/yr) of each category by
    county; `print` prints the hourly 2018 load (MW) of one county

Optional arguments
------------------

  - `-C|--county COUNTY`: county name as `fips.Counties` spells it (e.g.
    `Alameda`, `Baltimore City`) or its 5-digit FIPS code

  - `-c|--categories CATEGORIES`: comma-separated categories and/or groups
    (`public`, `commercial_gap`, `wholesale`, `all`); default `public`

  - `-d|--debug`: enable debug logging and traceback on exceptions

  - `-g|--groups`: add the `PublicServices.GROUPS` columns (`print` only)

  - `-h|--help`: show this help message and exit

  - `-o|--output OUTPUT`: write CSV to this file instead of printing

  - `-S|--state STATE`: two-letter state code

  - `--version`: show the package version and exit

  - `-w|--warning`: enable warning messages from python

Description
-----------

`public_services` supplies the loads that the
[`loads`](https://www.eudoxys.com/loads) package does not model: public
services (street lighting, traffic signals, drinking water, wastewater, water
conveyance pumping, electric transit, and public buildings) and the
commercial building activities outside ComStock's 14 prototypes. It covers
the 3,108 counties of the contiguous US and DC, on the `loads` 2018 basis.

Given a state and county, `public_services.public.PublicServices` returns a
frame that is expected to satisfy:

  1. **Shape.** 8760 hourly rows for 2018, tz-aware UTC, hour beginning,
     index named `timestamp`, with the columns of
     `loads.commercial.Commercial` (`elec_{baseload,cooling,heating,total,dg,net}_MW`,
     `nonelec_{baseload,cooling,heating,total}_MW`), plus one `{name}_MW`
     column per `collect` group.

  2. **Energy.** The sum of `elec_total_MW` over the year (MWh) equals the
     sum of the included categories' annual energies in
     `public_services.annual.Annual` (GWh × 1000), up to rounding to 4
     decimals per hour.

  3. **Invariants.** All values are nonnegative;
     `elec_total_MW = elec_baseload_MW + elec_cooling_MW + elec_heating_MW`
     with cooling and heating zero; `elec_net_MW = elec_total_MW`
     (`elec_dg_MW = 0`); `nonelec_` columns are zero; with `collect`
     covering every included category exactly once, the group columns sum to
     `elec_total_MW`.

  4. **Repeatability.** Results depend only on the checked-in data and the
     arguments (no downloads, no randomness).

`public_services.annual.Annual` returns the annual energy (GWh/yr) of each
category for every county, a state, or one county.

What the data shows
-------------------

The checked-in county table was built with the method below, and compared
with EIA retail sales and the county energy modeled by `loads`.

**National totals.** The categories total about 361 TWh/yr of retail-served
load in the contiguous US (2018 basis), 9.4% of EIA 2018 retail sales
(3,844 TWh). Public services are 244 TWh (6.3%). Another 12 TWh of bulk water
conveyance pumping (State Water Project, Central Arizona Project, Colorado
River Aqueduct) is bought at wholesale, so it is in neither `loads` nor
EIA-861 retail sales; it is in EIA-930 balancing-authority demand.

**Categories.**

| Category | Group | US TWh/yr | EIA sector | Hourly shape | In retail sales | Source | County key |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `streetlight` | public | 29.6 | commercial | dusk to dawn (sun below horizon) | yes | DOE 2020 LED Adoption Report (roadway, 2018) | urban pop. + 0.2 × rural pop. |
| `traffic_signal` | public | 1.0 | commercial | flat | yes | assumption: ~330k intersections × ~3 MWh | urban population |
| `water_supply` | public | 39.2 | commercial/industrial | morning and evening peaks, summer high | yes | EPRI/WRF 2013 | population served × state per-capita withdrawal (USGS 2015) |
| `wastewater` | public | 30.2 | commercial/industrial | late-morning influent peak | yes | EPRI/WRF 2013 | public-supply population (USGS 2015) |
| `conveyance_retail` | public | 1.2 | retail via WAPA | off-peak, summer high | yes | USBR CVP project-use forecast | pumping-plant location |
| `transit` | public | 6.1 | transportation | weekday commute peaks | yes | FTA NTD 2023, by agency | agency urbanized area, in-state counties |
| `public_assembly` | public | 88.0 | commercial | daytime and evening occupancy | yes | CBECS 2018 C13, C15 | region total by population |
| `public_order_safety` | public | 21.4 | commercial | 24-hour, daytime high | yes | CBECS 2018 | region total by population |
| `religious_worship` | public | 27.0 | commercial | Sunday-morning peak | yes | CBECS 2018 | region total by population |
| `service` | commercial_gap | 44.0 | commercial | weekday business hours | yes | CBECS 2018 | region total by population |
| `other_bldg` | commercial_gap | 69.0 | commercial | flat | yes | CBECS 2018 | region total by population |
| `vacant` | commercial_gap | 4.7 | commercial | flat | yes | CBECS 2018 | region total by population |
| `conveyance_wholesale` | wholesale | 12.0 | wholesale | off-peak, summer high | no | CWC/DWR 2019 (SWP 7.3), CAP (2.5), MWD (CRA 2.2) | pumping-plant location × lift |

The CBECS activities are those whose floor area `loads.commercial.Commercial`
drops as ComStock "no_match" floor area. Food sales is not included, because
the OpenEI "supermarket" floor area that `loads` uses maps to ComStock `CMR`.

**Gap against EIA in the states `loads` has modeled.** `loads` has 2018
county energy (`loads/wecc/county_mwh.csv`) for the 734 counties of AZ CA CO
ID MT NM NV OR SD TX UT WA WY. Gross use is EIA retail sales plus
behind-the-meter PV; the gap is gross use minus the model; "still missing" is
the gap minus the retail-served categories here
(`data/state_gap_coverage.csv`, GWh, built by `_build/build_gap.py`).

| State | Gross use (TWh) | Model (TWh) | Gap (TWh) | Public services (TWh) | Commercial gap (TWh) | Identified share of gap | Still missing (TWh) | Wholesale conveyance (TWh) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TX | 425.1 | 368.3 | 56.8 | 23.9 | 8.5 | 57% | 24.3 | 0.0 |
| WY | 16.9 | 8.6 | 8.3 | 0.4 | 0.2 | 6% | 7.8 | 0.0 |
| NV | 38.3 | 30.6 | 7.7 | 2.1 | 0.8 | 37% | 4.8 | 0.0 |
| AZ | 80.6 | 69.8 | 10.8 | 4.8 | 1.9 | 62% | 4.1 | 2.5 |
| WA | 90.2 | 80.8 | 9.3 | 4.6 | 2.0 | 70% | 2.8 | 0.0 |
| NM | 24.3 | 20.1 | 4.2 | 1.3 | 0.6 | 44% | 2.3 | 0.0 |
| MT | 14.9 | 12.9 | 2.0 | 0.6 | 0.3 | 46% | 1.1 | 0.0 |
| UT | 31.6 | 28.3 | 3.3 | 2.3 | 0.8 | 94% | 0.2 | 0.0 |
| CO | 57.0 | 51.8 | 5.2 | 3.8 | 1.5 | 102% | −0.1 | 0.0 |
| OR | 49.5 | 46.2 | 3.3 | 2.6 | 1.1 | 114% | −0.5 | 0.0 |
| ID | 23.8 | 25.0 | −1.2 | 1.1 | 0.5 | model above EIA | − | 0.0 |
| SD | 12.9 | 16.4 | −3.6 | 0.6 | 0.4 | model above EIA | − | 0.0 |
| CA | 268.1 | 326.2 | −58.1 | 27.0 | 10.6 | model above EIA | − | 9.5 |

  - In the 10 states where `loads` is below EIA, the gap is 110.8 TWh
    (13.4% of 828 TWh). The categories here cover 64.0 TWh of it (58%);
    public services alone cover 46.2 TWh (42%). Still missing: 46.8 TWh
    (5.6% of gross use), mostly in TX and WY. WY's residual is most likely
    industrial (mining, trona, oil and gas), not public services.

  - In CA, SD and ID `loads` is already above EIA, so adding these
    categories there widens an existing over-estimate.

  - In the modeled counties, the retail-served categories are a median 6.2%
    of the county total (`loads` model + these categories; interquartile
    range 4.3–8.4%) and public services a median 4.3%. Wholesale CAP
    pumping is about 87% of La Paz County AZ and SWP pumping about 41% of
    Kern County CA.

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
     wholesale.

  5. Transit: NTD 2023 electric propulsion and battery kWh by agency, spread
     over the counties of the agency's primary urbanized area within its own
     state by estimated urban population (WMATA over the whole Washington
     urbanized area).

  6. Buildings: CBECS 2018 electricity by principal activity and census
     region (Table C15); suppressed cells are filled from the national total
     (Table C13) by population; each region's total goes to its counties by
     population.

  7. Hourly shapes (`public_services.shapes`) are schedules in local solar
     time; street lighting follows computed sunset and sunrise.

What is not promised
--------------------

  - County values are allocations of national or project totals, not metered
    county data; county-level accuracy is untested.

  - Street lighting is the least certain category: the 2015 DOE Lighting
    Market Characterization stock count (48.2 million roadway luminaires,
    63 TWh) implies up to about twice the 29.6 TWh used.

  - Years are mixed (CBECS 2018, DOE 2018, EPRI ~2011, USGS 2015, NTD 2023,
    SWP 2019 planning value); all are used as 2018 stand-ins.

  - Wastewater is allocated by population, not plant flow and treatment
    level (the EPA 2022 Clean Watersheds Needs Survey would supply those).

  - Shapes other than street lighting are assumed schedules, and no category
    responds to weather.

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

  - `elec_{group}_MW`: hourly load of a `collect` group, MW.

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
    PublicServices -->|planned| loads[loads.Total]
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
from public_services.categories import CATEGORIES, PUBLIC, COMMERCIAL_GAP, WHOLESALE
from public_services.annual import Annual
from public_services.public import PublicServices
from public_services.cli import main
