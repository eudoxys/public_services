"""Build `public_services/data/state_gap_coverage.csv`

Compares EIA 2018 gross consumption (retail sales + behind-the-meter PV) with
the 2018 county energy modeled by `eudoxys/loads` and with the loads in
`data/county_public_loads.csv`, for the states that `loads` has modeled
(`loads/wecc/county_mwh.csv`).

Run from the repository root, with a clone of `eudoxys/loads`:

    python3 public_services/_build/build_gap.py LOADS_REPO [--refresh]

See `_build/README.md`.
"""
# pylint: disable=invalid-name
import os
import sys
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE,".cache-inputs")
DATA = os.path.join(os.path.dirname(HERE),"data")
EIA_SALES = "https://www.eia.gov/electricity/data/state/sales_annual_a.xlsx"

PUBLIC = ["streetlight_GWh","traffic_signal_GWh","water_supply_GWh","wastewater_GWh",
    "conveyance_retail_GWh","transit_GWh","public_assembly_GWh","public_order_safety_GWh",
    "religious_worship_GWh"]
"""Public-service categories served at retail"""

OTHER = ["service_GWh","other_bldg_GWh","vacant_GWh"]
"""Non-public commercial building activities outside ComStock"""

def build(loads_repo:str,refresh:bool=False) -> pd.DataFrame:
    """Build the state gap table (GWh)"""
    os.makedirs(CACHE,exist_ok=True)
    path = os.path.join(CACHE,"eia_state_sales.xlsx")
    if refresh or not os.path.exists(path):
        with urllib.request.urlopen(EIA_SALES,timeout=300) as response, open(path,"wb") as fh:
            fh.write(response.read())
    x = pd.read_excel(path,header=None,skiprows=3)
    x = x[x[0] == 2018].set_index(1)
    retail = x[19].astype(float) / 1e3
    pv = pd.read_csv(os.path.join(loads_repo,"loads","wecc","eia_smallscale_pv.csv"),index_col=0)["2018"]

    mwh = pd.read_csv(os.path.join(loads_repo,"loads","wecc","county_mwh.csv"),index_col=0)
    model = mwh[[i.endswith("2018") for i in mwh.index]].sum() / 1e3
    model.index = [k.rsplit(" ",1)[1] for k in model.index]
    model = model.groupby(level=0).sum()

    c = pd.read_csv(os.path.join(DATA,"county_public_loads.csv"),dtype={"fips":str})
    c["public"] = c[PUBLIC].sum(axis=1)
    c["other"] = c[OTHER].sum(axis=1)
    s = c.groupby("ST")[["public","other","conveyance_wholesale_GWh"]].sum()

    g = pd.DataFrame({"retail_GWh":retail,"btm_pv_GWh":pv}).reindex(model.index)
    g["gross_GWh"] = g.retail_GWh + g.btm_pv_GWh
    g["model_GWh"] = model
    g["gap_GWh"] = g.gross_GWh - g.model_GWh
    g["public_services_GWh"] = s.public
    g["other_commercial_GWh"] = s.other
    g["identified_GWh"] = g.public_services_GWh + g.other_commercial_GWh
    g["still_missing_GWh"] = g.gap_GWh - g.identified_GWh
    g["wholesale_conveyance_GWh"] = s.conveyance_wholesale_GWh
    g["identified_pct_of_gap"] = (100 * g.identified_GWh / g.gap_GWh).where(g.gap_GWh > 0)
    g.index.name = "ST"
    return g.round(1)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    assert len(args) == 1, "usage: build_gap.py LOADS_REPO [--refresh]"
    build(args[0],refresh="--refresh" in sys.argv).to_csv(os.path.join(DATA,"state_gap_coverage.csv"))
