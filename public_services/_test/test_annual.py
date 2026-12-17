"""Fast tests of `public_services.annual` on the checked-in county table"""

import pytest

from public_services import Annual, CATEGORIES
from public_services.annual import locate

def test_coverage():
    """The table covers the 3,108 CONUS counties + DC, no AK or HI, no gaps"""
    data = Annual()
    assert len(data) == 3108
    assert data.index.is_unique
    assert not data.ST.isin(["AK","HI"]).any()
    assert data.ST.nunique() == 49
    values = data[[f"{x}_GWh" for x in CATEGORIES]]
    assert values.notna().all().all()
    assert (values >= 0).all().all()

def test_national_totals():
    """Each category sums to its documented national total"""
    data = Annual()
    for name,info in CATEGORIES.items():
        assert data[f"{name}_GWh"].sum() / 1e3 == pytest.approx(info["TWh"],rel=0.01), name

def test_state_and_county():
    """State and county selections agree with the full table"""
    state = Annual("CA")
    assert len(state) == 58 and (state.ST == "CA").all()
    county = Annual("CA","Alameda")
    assert len(county) == 1 and county.index[0] == "06001"
    assert Annual("CA","06001").equals(county)

def test_names():
    """County names follow `fips.Counties` (no suffix; independent cities are 'City')"""
    assert locate("MD","Baltimore City").name == "24510"
    assert locate("MD","Baltimore").name == "24005"
    assert locate("NM","Doña Ana").name == "35013"
    assert locate("DC","District of Columbia").name == "11001"

@pytest.mark.parametrize("state,county",[("AK","Anchorage"),("CA","Nowhere"),("NV","06001")])
def test_bad_location(state,county):
    """Unknown or mismatched locations raise KeyError"""
    with pytest.raises(KeyError):
        locate(state,county)

def test_county_requires_state():
    """A county without a state is rejected"""
    with pytest.raises(ValueError):
        Annual(county="Alameda")
