"""Hourly public-service loads of a county

`PublicServices` returns a county's hourly 2018 public-service load in the
same columns as `loads.commercial.Commercial`, so that `loads` can add it as
another sector. Each category's annual energy (`public_services.annual.Annual`)
is spread over the hours with its shape (`public_services.shapes.loadshape`).

Examples
--------

Get the public-service load of Alameda County CA:

    from public_services import PublicServices
    print(PublicServices("CA","Alameda"))

which outputs

                               elec_baseload_MW  ...  nonelec_total_MW
    timestamp                                    ...
    2018-01-01 00:00:00+00:00          159.9885  ...               0.0
    2018-01-01 01:00:00+00:00          205.6464  ...               0.0
    2018-01-01 02:00:00+00:00          211.7333  ...               0.0
    2018-01-01 03:00:00+00:00          210.0300  ...               0.0
    2018-01-01 04:00:00+00:00          212.6822  ...               0.0
    ...                                     ...  ...               ...
    2018-12-31 19:00:00+00:00          174.0463  ...               0.0
    2018-12-31 20:00:00+00:00          172.9220  ...               0.0
    2018-12-31 21:00:00+00:00          172.3186  ...               0.0
    2018-12-31 22:00:00+00:00          166.3072  ...               0.0
    2018-12-31 23:00:00+00:00          163.6477  ...               0.0

    [8760 rows x 10 columns]

Get the average load of each service group, with the wholesale conveyance
pumping included:

    from public_services import PUBLIC, WHOLESALE
    data = PublicServices("CA","Alameda",
        categories=PUBLIC + WHOLESALE,
        collect=PublicServices.GROUPS)
    print(data[["elec_lighting_MW","elec_water_MW","elec_transit_MW",
        "elec_publicbuildings_MW","elec_otherbuildings_MW","elec_total_MW"]].mean().round(1))

which outputs

    elec_lighting_MW            21.2
    elec_water_MW              189.2
    elec_transit_MW             18.3
    elec_publicbuildings_MW     55.3
    elec_otherbuildings_MW       0.0
    elec_total_MW              284.0
    dtype: float64

`elec_otherbuildings_MW` is zero because `COMMERCIAL_GAP` was not included.

Caveats
-------

  - Loads do not respond to weather: `elec_cooling_MW` and
    `elec_heating_MW` are always zero and everything is in
    `elec_baseload_MW`.

  - `elec_dg_MW` is always zero and `elec_net_MW` equals `elec_total_MW`.
    All `nonelec_` columns are zero.

  - The index is the `loads` reference year 2018; the annual energies are
    2018-basis estimates (see the package documentation for their years).
"""

import logging

import pandas as pd

from public_services.annual import locate
from public_services.categories import CATEGORIES, PUBLIC
from public_services.shapes import loadshape as _category_shape, hourly_index

_logger = logging.getLogger(__file__)

COLUMNS = ["elec_baseload_MW","elec_cooling_MW","elec_heating_MW","elec_total_MW",
    "elec_dg_MW","elec_net_MW",
    "nonelec_baseload_MW","nonelec_cooling_MW","nonelec_heating_MW","nonelec_total_MW"]
"""Columns shared with `loads.commercial.Commercial`"""

class PublicServices(pd.DataFrame):
    """Hourly public-service load data frame (MW)"""

    GROUPS = {
        "elec_lighting": ["streetlight","traffic_signal"],
        "elec_water": ["water_supply","wastewater","conveyance_retail","conveyance_wholesale"],
        "elec_transit": ["transit"],
        "elec_publicbuildings": ["public_assembly","public_order_safety","religious_worship"],
        "elec_otherbuildings": ["service","other_bldg","vacant"],
        }
    """Default grouping of categories for the `collect` argument"""

    def __init__(self, # pylint: disable=too-many-locals
        state:str,
        county:str,
        *,
        categories:list[str]=None,
        collect:dict[str,list[str]]=None,
        loadshape:dict[str,pd.Series]=None,
        ):
        """Construct the hourly public-service load of a county

        Arguments
        ---------

          - `state`: two-letter state code (CONUS states and DC)

          - `county`: county name as `fips.Counties` spells it, or the 5-digit
            FIPS code

          - `categories`: categories to include (default
            `public_services.categories.PUBLIC`); add
            `public_services.categories.COMMERCIAL_GAP` for the non-public
            commercial building activities and
            `public_services.categories.WHOLESALE` for the wholesale
            conveyance pumping

          - `collect`: optional grouping of the included categories into
            extra columns, `{column_name: [category,...]}` (e.g.
            `PublicServices.GROUPS`); `_MW` is appended to each name, and
            categories not included contribute nothing

          - `loadshape`: optional `{category: series}` of hourly shapes that
            replace the built-in ones; each is reindexed to the 2018 index
            and normalized to mean 1.0

        Returns
        -------

          - 8760 hourly rows (2018, UTC, hour beginning, index `timestamp`)
            with the `COLUMNS` (MW), plus one `{name}_MW` column per `collect`
            entry

        Exceptions
        ----------

          - `KeyError`: unknown state or county
          - `ValueError`: unknown category, or a `collect` that names a
            category twice
        """
        categories = list(PUBLIC if categories is None else categories)
        unknown = [x for x in categories if x not in CATEGORIES]
        if unknown:
            raise ValueError(f"unknown categories {unknown}")
        if collect is not None:
            members = [x for y in collect.values() for x in y]
            if len(members) != len(set(members)):
                raise ValueError(f"{collect=} has duplicate entries")
            unknown = [x for x in members if x not in CATEGORIES]
            if unknown:
                raise ValueError(f"unknown categories {unknown} in collect")

        row = locate(state,county)
        index = hourly_index(2018)
        hourly = {}
        for category in categories:
            energy = float(row[f"{category}_GWh"]) * 1e3 # MWh/yr
            if loadshape is not None and category in loadshape:
                shape = loadshape[category].reindex(index).fillna(0).astype(float)
                if not shape.mean() > 0:
                    raise ValueError(f"loadshape for {category=} is all zero")
                shape = shape / shape.mean()
            elif energy > 0:
                shape = _category_shape(category,row.latitude,row.longitude,index)
            else:
                shape = pd.Series(1.0,index=index)
            hourly[category] = energy / len(index) * shape
            _logger.debug("%s %s %s %.1f MWh",state,county,category,energy)

        data = pd.DataFrame(0.0,index=index,columns=COLUMNS)
        total = sum(hourly.values()) if hourly else pd.Series(0.0,index=index)
        data["elec_baseload_MW"] = total
        data["elec_total_MW"] = total
        data["elec_net_MW"] = total
        for name,members in (collect or {}).items():
            data[f"{name}_MW"] = sum((hourly[x] for x in members if x in hourly),pd.Series(0.0,index=index))
        data = data.round(4)
        data.index.name = "timestamp"
        super().__init__(data)

    @classmethod
    def makeargs(cls,**kwargs):
        """@private Return dict of accepted kwargs by this class constructor"""
        return {x:y for x,y in kwargs.items()
            if x in cls.__init__.__annotations__}
