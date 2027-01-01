"""Hourly public-service loads of a county

`PublicServices` returns a county's hourly public-service load in the same
columns as `loads.commercial.Commercial`. With
`collect=PublicServices.SECTORS` it adds `elec_commercial_MW` and
`elec_transportation_MW`, the parts that `loads.Total` folds into its
commercial and transportation sectors (DESIGN.md decision 12). Each
category's annual energy (`public_services.annual.Annual`) is spread over the
hours with its shape (`public_services.shapes.loadshape`).

Examples
--------

Get the public-service load of Alameda County CA:

    from public_services import PublicServices
    print(PublicServices("CA","Alameda"))

which outputs

                               elec_baseload_MW  ...  nonelec_total_MW
    timestamp                                    ...
    2018-01-01 00:00:00+00:00          194.7031  ...               0.0
    2018-01-01 01:00:00+00:00          240.3610  ...               0.0
    2018-01-01 02:00:00+00:00          246.4479  ...               0.0
    2018-01-01 03:00:00+00:00          244.7446  ...               0.0
    2018-01-01 04:00:00+00:00          253.1825  ...               0.0
    ...                                     ...  ...               ...
    2018-12-31 19:00:00+00:00          220.4074  ...               0.0
    2018-12-31 20:00:00+00:00          219.2831  ...               0.0
    2018-12-31 21:00:00+00:00          218.6797  ...               0.0
    2018-12-31 22:00:00+00:00          206.8732  ...               0.0
    2018-12-31 23:00:00+00:00          198.4186  ...               0.0

    [8760 rows x 10 columns]

Get the average load in the `loads` sectors it is folded into:

    data = PublicServices("CA","Alameda",collect=PublicServices.SECTORS)
    print(data[["elec_commercial_MW","elec_transportation_MW","elec_total_MW"]].mean().round(1))

which outputs

    elec_commercial_MW        265.7
    elec_transportation_MW     18.3
    elec_total_MW             284.0
    dtype: float64

Get the average load of each service group in 2020 (a leap year, 8784 hours,
same annual energy):

    data = PublicServices("CA","Alameda",2020,collect=PublicServices.GROUPS)
    print(len(data))
    print(data[["elec_lighting_MW","elec_water_MW","elec_transit_MW",
        "elec_publicbuildings_MW","elec_total_MW"]].mean().round(1))

which outputs

    8784
    elec_lighting_MW            21.1
    elec_water_MW              188.7
    elec_transit_MW             18.2
    elec_publicbuildings_MW     55.2
    elec_total_MW              283.2
    dtype: float64

Caveats
-------

  - Loads do not respond to weather: `elec_cooling_MW` and
    `elec_heating_MW` are always zero and everything is in
    `elec_baseload_MW`.

  - `elec_dg_MW` is always zero and `elec_net_MW` equals `elec_total_MW`.
    All `nonelec_` columns are zero.

  - The index is the `loads` reference year 2018; the annual energies are
    2018-basis estimates (see the package documentation for their years).

  - Conveyance pumping plants with a known capacity are limited to it
    (`capacity=True`, DESIGN.md decision 14). For La Paz AZ, the wholesale
    pumping peak falls from 464.8 MW to 342.3 MW (Mark Wilmer at most
    300 MW), with the monthly energy unchanged.
"""

import logging

import pandas as pd

from public_services.annual import locate, plants
from public_services.categories import CATEGORIES, PUBLIC, SECTORS
from public_services.shapes import loadshape as _category_shape, hourly_index, limit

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
        }
    """Service groups for the `collect` argument"""

    SECTORS = {f"elec_{x}":y for x,y in SECTORS.items()}
    """`loads` sectors for the `collect` argument: `elec_commercial` and
    `elec_transportation` (DESIGN.md decision 12)"""

    def __init__(self, # pylint: disable=too-many-locals,too-many-arguments
        state:str,
        county:str,
        year:int=2018,
        *,
        categories:list[str]=None,
        collect:dict[str,list[str]]=None,
        loadshape:dict[str,pd.Series]=None,
        capacity:bool=True,
        ):
        """Construct the hourly public-service load of a county

        Arguments
        ---------

          - `state`: two-letter state code (CONUS states and DC)

          - `county`: county name as `fips.Counties` spells it, or the 5-digit
            FIPS code

          - `year`: calendar year of the hourly index (default 2018, the
            `loads` reference year); the annual energies are the same in every
            year, and the shapes follow that year's calendar and sun

          - `categories`: categories to include (default
            `public_services.categories.PUBLIC`, every category, including the
            wholesale conveyance pumping); use
            `public_services.categories.RETAIL` to leave out the loads that are
            outside EIA-861 retail sales

          - `collect`: optional grouping of the included categories into
            extra columns, `{column_name: [category,...]}` (e.g.
            `PublicServices.GROUPS` or `PublicServices.SECTORS`); `_MW` is appended to each name, and
            categories not included contribute nothing

          - `loadshape`: optional `{category: series}` of hourly shapes that
            replace the built-in ones; each is reindexed to the `year` index
            and normalized to mean 1.0

          - `capacity`: limit the conveyance pumping of each plant with a
            known capacity to that capacity (default `True`; DESIGN.md
            decision 14); the annual and monthly energy do not change

        Returns
        -------

          - hourly rows for `year` (8760, or 8784 in leap years; UTC, hour
            beginning, index `timestamp`)
            with the `COLUMNS` (MW), plus one `{name}_MW` column per `collect`
            entry

        Exceptions
        ----------

          - `KeyError`: unknown state or county
          - `AssertionError`: `year` not an integer
          - `ValueError`: unknown category, or a `collect` group that names a
            category twice (a category may appear in several groups, e.g.
            `PublicServices.GROUPS | PublicServices.SECTORS`)
        """
        assert isinstance(year,int), f"{year=} must be an integer"
        categories = list(PUBLIC if categories is None else categories)
        unknown = [x for x in categories if x not in CATEGORIES]
        if unknown:
            raise ValueError(f"unknown categories {unknown}")
        if collect is not None:
            for name,members in collect.items():
                if len(members) != len(set(members)):
                    raise ValueError(f"collect group {name!r} names a category twice")
            members = [x for y in collect.values() for x in y]
            unknown = [x for x in members if x not in CATEGORIES]
            if unknown:
                raise ValueError(f"unknown categories {unknown} in collect")

        row = locate(state,county)
        index = hourly_index(year)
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
            if capacity and category in ("conveyance_retail","conveyance_wholesale"):
                hourly[category] = _limit_plants(hourly[category],row.name,category,shape)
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

def _limit_plants(power:pd.Series,fips:str,category:str,shape:pd.Series) -> pd.Series:
    """@private Limit the conveyance load of a county plant by plant (DESIGN.md decision 14)

    Each plant with a capacity gets its own energy on the category's shape,
    limited to its capacity; the rest of the county's energy keeps the shape.
    """
    found = plants(fips)
    found = found[(found.category == category) & (found.capacity_MW > 0)]
    if found.empty:
        return power
    total = float(power.sum())
    result = pd.Series(0.0,index=power.index)
    for plant in found.itertuples():
        energy = min(plant.GWh * 1e3,total)
        part = energy / len(power) * shape
        result += limit(part,float(plant.capacity_MW))
        total -= energy
    return result + max(total,0.0) / len(power) * shape

