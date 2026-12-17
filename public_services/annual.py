"""Annual county energy of public-service and other non-modeled loads

`Annual` reads the curated table `public_services/data/county_public_loads.csv`
(3,108 CONUS counties + DC, GWh/yr, 2018 basis) and returns the energy of each
load category, optionally for one state or one county.

Examples
--------

Get the annual energy of all categories for Alameda County CA:

    from public_services import Annual
    print(Annual("CA","Alameda").T.round(1))

which outputs

    fips                        06001
    ST                             CA
    county                    Alameda
    streetlight_GWh           179.336
    traffic_signal_GWh        6.35524
    water_supply_GWh          229.208
    wastewater_GWh            177.655
    conveyance_retail_GWh     545.607
    transit_GWh               160.155
    public_assembly_GWh       308.336
    public_order_safety_GWh    88.096
    religious_worship_GWh      88.096
    service_GWh               176.192
    other_bldg_GWh            264.288
    vacant_GWh                8.72227
    conveyance_wholesale_GWh  705.011

(`.round(1)` leaves values with more digits when a column holds mixed types.)

Get the state totals in TWh:

    print(Annual().groupby("ST").sum(numeric_only=True).sum(axis=1).div(1e3).round(1).head())

which outputs

    ST
    AL     5.7
    AR     3.4
    AZ     9.2
    CA    47.1
    CO     5.3
    dtype: float64

Caveats
-------

  - County values are national (or project) totals spread with allocation
    keys (population, urban population, water use, plant location), not
    metered county data. See the package documentation for each key.
"""

import os

import pandas as pd

from public_services.categories import CATEGORIES

DATAFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),"data","county_public_loads.csv")
"""Path of the curated county table"""

_DATA = None

def _data() -> pd.DataFrame:
    """@private Load the curated county table once"""
    global _DATA # pylint: disable=global-statement
    if _DATA is None:
        _DATA = pd.read_csv(DATAFILE,dtype={"fips":str},encoding="utf-8").set_index("fips")
    return _DATA

def locate(state:str,county:str) -> pd.Series:
    """Find a county row by state and county name or FIPS code

    Arguments
    ---------

      - `state`: two-letter state code (e.g., `"CA"`)

      - `county`: county name as `fips.Counties` spells it, without
        "County" (e.g., `"Alameda"`, `"Baltimore City"`), or the 5-digit FIPS
        code

    Returns
    -------

      - `pandas.Series`: the county's row of the curated table, including
        `latitude` and `longitude` of its centroid

    Exceptions
    ----------

      - `KeyError`: no such state or county (AK and HI are not covered)
    """
    data = _data()
    if county in data.index:
        row = data.loc[county]
        if row.ST != state:
            raise KeyError(f"FIPS {county} is in {row.ST}, not {state}")
        return row
    found = data[(data.ST == state) & (data.county == county)]
    if len(found) != 1:
        if not (data.ST == state).any():
            raise KeyError(f"{state=} is not covered (CONUS states and DC only)")
        raise KeyError(f"{county=} not found in {state=}")
    return found.iloc[0]

class Annual(pd.DataFrame):
    """Annual energy (GWh/yr) by county and category"""

    def __init__(self,
        state:str=None,
        county:str=None,
        ):
        """Construct the annual energy table

        Arguments
        ---------

          - `state`: two-letter state code (default all CONUS states and DC)

          - `county`: county name or FIPS code (default all counties in
            `state`); requires `state`

        Returns
        -------

          - one row per county, indexed by `fips`, with columns `ST`,
            `county` and one `{category}_GWh` column per category in
            `public_services.categories.CATEGORIES`

        Exceptions
        ----------

          - `KeyError`: unknown state or county
          - `ValueError`: `county` given without `state`
        """
        data = _data()
        columns = ["ST","county"] + [f"{x}_GWh" for x in CATEGORIES]
        if county is not None:
            if state is None:
                raise ValueError("county requires state")
            row = locate(state,county)
            data = data.loc[[row.name],columns]
        elif state is not None:
            if not (data.ST == state).any():
                raise KeyError(f"{state=} is not covered (CONUS states and DC only)")
            data = data.loc[data.ST == state,columns]
        else:
            data = data[columns]
        super().__init__(data.copy())
