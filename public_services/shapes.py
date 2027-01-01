"""Hourly load shapes for public-service load categories

Each category has a normalized hourly shape (mean 1.0 over the requested
index) that turns an annual energy into hourly power. Shapes are schedules,
not models: they do not respond to weather (see Caveats).

Time of day and day of week are taken in local *solar* time at the county
centroid, i.e., UTC shifted by longitude/15 hours, so no time-zone or
daylight-saving data is needed.

Examples
--------

The 2018 street-lighting shape for Alameda County CA is the fraction of each
hour that the sun is below the horizon at the county centroid:

    import pandas as pd
    from public_services.shapes import loadshape, hourly_index
    shape = loadshape("streetlight",37.6471,-121.912,hourly_index())
    print(shape.loc["2018-06-21 02:00":"2018-06-21 06:00"].round(3))
    print(f"lit fraction of the year: {(shape > 0).mean():.3f}, mean {shape.mean():.3f}")

which outputs

    timestamp
    2018-06-21 02:00:00+00:00    0.000
    2018-06-21 03:00:00+00:00    1.004
    2018-06-21 04:00:00+00:00    2.007
    2018-06-21 05:00:00+00:00    2.007
    2018-06-21 06:00:00+00:00    2.007
    Freq: h, Name: streetlight, dtype: float64
    lit fraction of the year: 0.529, mean 1.000

The lights come on during the 03:00 UTC hour (about 20:30 PDT) and the shape is
2.007 while lit, because the lamps burn about half the hours of the year.

Caveats
-------

  - All profiles except `streetlight` are assumptions (schedules typical of
    each service), not fitted to metered data. Replace one with the
    `loadshape` argument of `public_services.public.PublicServices` when
    metered data is available.

  - Building categories (`public_assembly`, `public_order_safety`,
    `religious_worship`) have occupancy schedules only; their heating and cooling response to weather is not
    modeled.

  - Street lights are assumed to switch at sunset and sunrise (solar
    elevation 0°), with constant power while on (no dimming).

  - Conveyance shapes are limited to plant capacity by `limit`, which
    `public_services.public.PublicServices` applies to the plants in
    `data/conveyance_plants.csv` that have one.

References
----------

  - NOAA solar position approximation (declination and equation of time),
    https://gml.noaa.gov/grad/solcalc/solareqns.PDF
"""

import numpy as np
import pandas as pd

def hourly_index(year:int=2018) -> pd.DatetimeIndex:
    """Hourly UTC hour-beginning index for a calendar year

    Arguments
    ---------

      - `year`: calendar year (default 2018, the `loads` reference year)

    Returns
    -------

      - `pandas.DatetimeIndex`: tz-aware UTC, named `timestamp`, 8760 rows
        (8784 in leap years)
    """
    index = pd.date_range(f"{year}-01-01",f"{year+1}-01-01",freq="1h",tz="UTC",inclusive="left")
    index.name = "timestamp"
    return index

def _solar_elevation(times:pd.DatetimeIndex,latitude:float,longitude:float) -> np.ndarray:
    """@private Solar elevation (degrees) by the NOAA approximation"""
    doy = times.day_of_year.values
    hour = times.hour.values + times.minute.values / 60
    gamma = 2 * np.pi / 365 * (doy - 1 + (hour - 12) / 24)
    eqtime = 229.18 * (0.000075 + 0.001868 * np.cos(gamma) - 0.032077 * np.sin(gamma)
        - 0.014615 * np.cos(2 * gamma) - 0.040849 * np.sin(2 * gamma))
    decl = (0.006918 - 0.399912 * np.cos(gamma) + 0.070257 * np.sin(gamma)
        - 0.006758 * np.cos(2 * gamma) + 0.000907 * np.sin(2 * gamma)
        - 0.002697 * np.cos(3 * gamma) + 0.00148 * np.sin(3 * gamma))
    tst = hour * 60 + eqtime + 4 * longitude # true solar time, minutes
    ha = np.radians(tst / 4 - 180)
    lat = np.radians(latitude)
    cosz = np.sin(lat) * np.sin(decl) + np.cos(lat) * np.cos(decl) * np.cos(ha)
    return 90 - np.degrees(np.arccos(np.clip(cosz,-1,1)))

def _local(index:pd.DatetimeIndex,longitude:float) -> pd.DatetimeIndex:
    """@private Local solar (mean) time at the given longitude, as naive timestamps"""
    return index.tz_convert(None) + pd.to_timedelta(longitude / 15,unit="h")

def _season(index:pd.DatetimeIndex,amplitude:float) -> np.ndarray:
    """@private Seasonal multiplier peaking in mid July"""
    return 1 + amplitude * np.cos(2 * np.pi * (index.day_of_year.values - 196) / 365)

def _diurnal(local:pd.DatetimeIndex,weekday:list[float],weekend:list[float]|None=None,
        sunday:list[float]|None=None) -> np.ndarray:
    """@private Hour-of-day profile looked up by local hour and day type"""
    hours = local.hour.values
    dow = local.day_of_week.values
    result = np.asarray(weekday,dtype=float)[hours]
    if weekend is not None:
        result = np.where(dow >= 5,np.asarray(weekend,dtype=float)[hours],result)
    if sunday is not None:
        result = np.where(dow == 6,np.asarray(sunday,dtype=float)[hours],result)
    return result

# hour-of-day profiles (local solar hour 0..23); assumptions, see module Caveats
_WATER = [0.75,0.7,0.7,0.7,0.75,0.9,1.1,1.25,1.25,1.15,1.1,1.05,
          1.05,1.0,1.0,1.0,1.05,1.15,1.2,1.2,1.1,1.0,0.9,0.8]
_SEWER = [0.95,0.9,0.85,0.85,0.85,0.85,0.9,0.95,1.05,1.12,1.15,1.15,
          1.12,1.1,1.08,1.05,1.03,1.03,1.05,1.07,1.07,1.05,1.0,0.98]
_OFFPEAK = [1.4,1.4,1.4,1.4,1.4,1.4,1.2,0.9,0.8,0.8,0.8,0.8,
            0.8,0.7,0.6,0.6,0.6,0.6,0.6,0.7,0.9,1.1,1.3,1.4]
_TRANSIT_WD = [0.3,0.2,0.2,0.2,0.4,0.8,1.2,1.5,1.5,1.2,1.0,1.0,
               1.0,1.0,1.1,1.3,1.5,1.5,1.3,1.0,0.8,0.7,0.6,0.4]
_TRANSIT_WE = [0.3,0.2,0.2,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,0.9,
               0.9,0.9,0.9,0.9,0.9,0.9,0.8,0.7,0.6,0.5,0.4,0.3]
_ASSEMBLY = [0.5]*8 + [0.8,1.1,1.2,1.2,1.2,1.2,1.2,1.2,1.3,1.4,1.4,1.4,1.3,1.0] + [0.6,0.5]
_SAFETY = [0.9]*6 + [1.0]*2 + [1.1]*10 + [1.0]*3 + [0.9]*3
_WORSHIP_WD = [0.5]*8 + [0.7]*10 + [0.8]*4 + [0.5]*2
_WORSHIP_SUN = [0.5]*7 + [1.2,2.5,2.8,2.8,2.5,1.5,1.0] + [0.8]*6 + [0.6,0.5,0.5,0.5]

def _streetlight(index,latitude,longitude):
    """@private Fraction of each hour with the sun below the horizon"""
    lit = np.zeros(len(index))
    for minute in (7.5,22.5,37.5,52.5):
        times = index + pd.to_timedelta(minute,unit="min")
        lit += (_solar_elevation(times,latitude,longitude) < 0) / 4
    return lit

def _shape(category,index,latitude,longitude): # pylint: disable=too-many-return-statements
    """@private Unnormalized shape"""
    local = _local(index,longitude)
    if category == "streetlight":
        return _streetlight(index,latitude,longitude)
    if category == "traffic_signal":
        return np.ones(len(index))
    if category == "water_supply":
        return _diurnal(local,_WATER) * _season(index,0.15)
    if category == "wastewater":
        return _diurnal(local,_SEWER)
    if category in ("conveyance_retail","conveyance_wholesale"):
        return _diurnal(local,_OFFPEAK) * _season(index,0.3)
    if category == "transit":
        return _diurnal(local,_TRANSIT_WD,_TRANSIT_WE)
    if category == "public_assembly":
        return _diurnal(local,_ASSEMBLY)
    if category == "public_order_safety":
        return _diurnal(local,_SAFETY)
    if category == "religious_worship":
        return _diurnal(local,_WORSHIP_WD,_WORSHIP_WD,_WORSHIP_SUN)
    raise ValueError(f"{category=} is not a known category")

def limit(power:pd.Series,capacity:float) -> pd.Series:
    """Limit an hourly load to a capacity and keep its monthly energy

    Arguments
    ---------

      - `power`: hourly load (MW), tz-aware UTC index

      - `capacity`: largest load (MW), such as the pumping capacity of a plant

    Returns
    -------

      - `pandas.Series`: the load, at most `capacity` in every hour. In each
        (UTC) month, the energy above the capacity is moved to the hours below
        it, in proportion to their headroom (`capacity` less the load), so the
        monthly energy does not change. If a month has more energy than
        `capacity` times its hours, the rest is moved to the other months in
        the same way. The annual energy does not change.

    Exceptions
    ----------

      - `ValueError`: `capacity` is not positive, or the energy is more than
        `capacity` times the hours
    """
    if not capacity > 0:
        raise ValueError(f"{capacity=} must be positive")
    if power.sum() > capacity * len(power) * (1 + 1e-9):
        raise ValueError(f"the energy ({power.sum():.0f} MWh) is more than {capacity} MW can "
            f"deliver in {len(power)} hours")
    def fill(values):
        excess = (values - capacity).clip(lower=0).sum()
        values = values.clip(upper=capacity)
        room = capacity - values
        if excess > 0 and room.sum() > 0:
            values = values + room * min(excess / room.sum(),1.0)
        return values,max(excess - room.sum(),0.0)
    months = power.index.tz_convert(None).to_period("M")
    parts = []
    left = 0.0
    for _,values in power.groupby(months):
        values,rest = fill(values)
        parts.append(values)
        left += rest
    result = pd.concat(parts).reindex(power.index)
    if left > 0: # months without room: spread the rest over the year
        room = capacity - result
        result = result + room * (left / room.sum())
    return result.rename(power.name)

def loadshape(category:str,latitude:float,longitude:float,index:pd.DatetimeIndex) -> pd.Series:
    """Normalized hourly shape of a category at a location

    Arguments
    ---------

      - `category`: one of `public_services.public.CATEGORIES`

      - `latitude`, `longitude`: location in degrees (county centroid)

      - `index`: tz-aware hourly UTC index (see `hourly_index`)

    Returns
    -------

      - `pandas.Series`: nonnegative shape with mean 1.0 over `index`, named
        after the category, so `annual_MWh / len(index) * shape` is hourly MW
        with the annual energy preserved

    Exceptions
    ----------

      - `ValueError`: unknown category, or a location where the shape is zero
        over the whole index
    """
    assert index.tz is not None, "index must be tz-aware"
    values = np.asarray(_shape(category,index,latitude,longitude),dtype=float)
    mean = values.mean()
    if not mean > 0:
        raise ValueError(f"{category=} has an all-zero shape at {latitude=}, {longitude=}")
    return pd.Series(values / mean,index=index,name=category)
