"""Fast tests of `public_services.shapes`"""

import numpy as np
import pandas as pd
import pytest

from public_services import CATEGORIES
from public_services.shapes import loadshape, hourly_index

LAT,LON = 37.6471,-121.912 # Alameda CA centroid

def test_index():
    """The index is hourly, UTC, hour beginning, named timestamp"""
    index = hourly_index()
    assert len(index) == 8760 and str(index.tz) == "UTC" and index.name == "timestamp"
    assert index[0] == pd.Timestamp("2018-01-01 00:00",tz="UTC")
    assert len(hourly_index(2020)) == 8784

@pytest.mark.parametrize("category",list(CATEGORIES))
def test_normalized(category):
    """Every shape is nonnegative with mean 1"""
    shape = loadshape(category,LAT,LON,hourly_index())
    assert (shape >= 0).all()
    assert shape.mean() == pytest.approx(1.0)
    assert shape.name == category

def test_streetlight_night():
    """Street lights are off at local noon and on at local midnight"""
    shape = loadshape("streetlight",LAT,LON,hourly_index())
    assert shape.loc["2018-06-21 20:00"] == 0 # ~13:00 PDT
    assert shape.loc["2018-06-21 08:00"] > 0 # ~01:00 PDT
    lit = (shape > 0).mean()
    assert 0.45 < lit < 0.6
    # winter nights are longer than summer nights
    night = shape.groupby(shape.index.month).apply(lambda x: (x > 0).mean())
    assert night[12] > night[6]

def test_transit_weekend():
    """Transit runs less on weekends than on weekdays"""
    shape = loadshape("transit",LAT,LON,hourly_index())
    local = shape.index.tz_convert("America/Los_Angeles")
    assert shape[local.day_of_week >= 5].mean() < shape[local.day_of_week < 5].mean()

def test_unknown_category():
    """An unknown category raises ValueError"""
    with pytest.raises(ValueError):
        loadshape("nothing",LAT,LON,hourly_index())

def test_naive_index():
    """A naive index is rejected"""
    with pytest.raises(AssertionError):
        loadshape("transit",LAT,LON,pd.date_range("2018-01-01",periods=24,freq="1h"))

def test_flat():
    """Flat categories are exactly 1"""
    assert np.allclose(loadshape("traffic_signal",LAT,LON,hourly_index()),1.0)

def test_limit():
    """`limit` caps the load and keeps the monthly and annual energy"""
    from public_services.shapes import limit # pylint: disable=import-outside-toplevel
    index = hourly_index()
    power = pd.Series(100 + 80 * np.sin(np.arange(len(index)) / 7.0),index=index)
    capped = limit(power,120.0)
    assert capped.max() <= 120.0 + 1e-9 and capped.min() >= 0
    assert np.allclose(capped.groupby(index.month).sum(),power.groupby(index.month).sum())
    # a month with more energy than the capacity moves the rest to other months
    power[index.month == 7] = 150.0
    capped = limit(power,130.0)
    assert capped.max() <= 130.0 + 1e-9
    assert capped.sum() == pytest.approx(power.sum())
    with pytest.raises(ValueError):
        limit(pd.Series(10.0,index=index),5.0)
    with pytest.raises(ValueError):
        limit(power,0.0)
