"""Fast tests of `public_services.public.PublicServices` on Alameda CA"""

import pandas as pd
import pytest

from public_services import PublicServices, Annual, PUBLIC, RETAIL, WHOLESALE, SECTORS
from public_services.public import COLUMNS

@pytest.fixture(scope="module",name="alameda")
def fixture_alameda():
    """Alameda CA with the default categories, grouped by service and sector"""
    return PublicServices("CA","Alameda",collect=PublicServices.GROUPS | PublicServices.SECTORS)

def test_contract(alameda):
    """Shape, index and the `loads.commercial.Commercial` columns"""
    assert len(alameda) == 8760
    assert alameda.index.name == "timestamp" and str(alameda.index.tz) == "UTC"
    for column in COLUMNS:
        assert column in alameda.columns
    assert (alameda >= 0).all().all()

def test_invariants(alameda):
    """Totals, zero columns and group sums"""
    total = alameda.elec_baseload_MW + alameda.elec_cooling_MW + alameda.elec_heating_MW
    assert (alameda.elec_total_MW - total).abs().max() < 1e-3
    assert (alameda.elec_net_MW == alameda.elec_total_MW).all()
    for column in ["elec_cooling_MW","elec_heating_MW","elec_dg_MW"] + [x for x in COLUMNS if x.startswith("nonelec_")]:
        assert (alameda[column] == 0).all(), column
    groups = alameda[[f"{x}_MW" for x in PublicServices.GROUPS]].sum(axis=1)
    assert (groups - alameda.elec_total_MW).abs().max() < 1e-2
    sectors = alameda.elec_commercial_MW + alameda.elec_transportation_MW
    assert (sectors - alameda.elec_total_MW).abs().max() < 1e-2
    assert alameda.elec_transportation_MW.sum() > 0

@pytest.mark.parametrize("categories",[None,RETAIL,WHOLESALE,["streetlight"]])
def test_energy(categories):
    """Annual energy equals the `Annual` total of the included categories"""
    data = PublicServices("CA","Alameda",categories=categories)
    annual = Annual("CA","Alameda").iloc[0]
    expected = sum(annual[f"{x}_GWh"] for x in (categories or PUBLIC)) * 1e3
    assert data.elec_total_MW.sum() == pytest.approx(expected,abs=1.0)

def test_defaults():
    """The default is every category, wholesale conveyance included; sectors cover all"""
    assert set(PUBLIC) >= set(RETAIL) | set(WHOLESALE)
    assert sorted(SECTORS["commercial"] + SECTORS["transportation"]) == sorted(PUBLIC)
    assert SECTORS["transportation"] == ["transit"]

@pytest.mark.parametrize("year,hours",[(2018,8760),(2020,8784),(2023,8760)])
def test_year(year,hours):
    """Any year gives its calendar's hours and the same annual energy"""
    data = PublicServices("CA","Alameda",year)
    assert len(data) == hours and data.index[0].year == year and data.index[-1].year == year
    expected = sum(Annual("CA","Alameda").iloc[0][f"{x}_GWh"] for x in PUBLIC) * 1e3
    assert data.elec_total_MW.sum() == pytest.approx(expected,abs=1.0)

def test_year_shapes_differ():
    """Shapes follow the calendar: 2018 and 2019 start on different weekdays"""
    a = PublicServices("CA","Alameda",2018,categories=["transit"]).elec_total_MW.values[:168]
    b = PublicServices("CA","Alameda",2019,categories=["transit"]).elec_total_MW.values[:168]
    assert not (a == b).all()

def test_loadshape_override():
    """A supplied loadshape replaces the built-in one and keeps the energy"""
    index = pd.date_range("2018-01-01",periods=8760,freq="1h",tz="UTC")
    flat = pd.Series(5.0,index=index)
    data = PublicServices("CA","Alameda",categories=["streetlight"],loadshape={"streetlight":flat})
    assert data.elec_total_MW.std() < 1e-3
    assert data.elec_total_MW.sum() == pytest.approx(Annual("CA","Alameda").iloc[0].streetlight_GWh * 1e3,abs=1.0)

def test_bad_arguments():
    """Unknown categories, duplicate groups and unknown counties are rejected"""
    with pytest.raises(ValueError):
        PublicServices("CA","Alameda",categories=["nothing"])
    with pytest.raises(ValueError):
        PublicServices("CA","Alameda",collect={"a":["transit","transit"]})
    with pytest.raises(KeyError):
        PublicServices("HI","Honolulu")
    with pytest.raises(AssertionError):
        PublicServices("CA","Alameda","2018")

def test_makeargs():
    """`makeargs` keeps only constructor arguments, as `loads` CLI dispatch expects"""
    assert PublicServices.makeargs(state="CA",county="Alameda",year=2018,building_type="X") \
        == {"state":"CA","county":"Alameda","year":2018}

def test_capacity():
    """The CAP plants in La Paz AZ stay within their capacity; the energy does not change"""
    free = PublicServices("AZ","La Paz",categories=["conveyance_wholesale"],capacity=False)["elec_total_MW"]
    capped = PublicServices("AZ","La Paz",categories=["conveyance_wholesale"])["elec_total_MW"]
    assert free.max() > 368 # 300 MW Mark Wilmer + 68 MW Bouse Hills and Little Harquahala
    assert capped.max() <= 368
    months = free.index.month
    assert (free.groupby(months).sum() - capped.groupby(months).sum()).abs().max() < 0.1
    assert capped.sum() == pytest.approx(free.sum(),rel=1e-6)

def test_capacity_elsewhere(alameda):
    """Counties without plant capacities do not change"""
    free = PublicServices("CA","Alameda",collect=PublicServices.GROUPS | PublicServices.SECTORS,capacity=False)
    assert (free["elec_total_MW"] == alameda["elec_total_MW"]).all()
