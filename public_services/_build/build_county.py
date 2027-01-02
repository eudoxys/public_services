"""Build `public_services/data/county_public_loads.csv` and `conveyance_plants.csv`

Downloads the public inputs into `_build/.cache-inputs/` (gitignored) and
writes the curated county table of annual public-service and other
non-modeled loads (GWh/yr, 2018 basis) for the 3,108 CONUS counties + DC,
and the table of conveyance pumping plants with their energy and capacity
(DESIGN.md decision 14).

Run from the repository root:

    python3 public_services/_build/build_county.py [--refresh]
    python3 public_services/_build/build_county.py --plants   # plants only, no downloads

See `_build/README.md` for the sources and the method.
"""
# pylint: disable=invalid-name
import os
import sys
import json
import zipfile
import urllib.request

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE,".cache-inputs")
OUTPUT = os.path.join(os.path.dirname(HERE),"data","county_public_loads.csv")
PLANTS = os.path.join(os.path.dirname(HERE),"data","conveyance_plants.csv")

SOURCES = {
    "popest.csv": "https://www2.census.gov/programs-surveys/popest/datasets/2010-2019/counties/totals/co-est2019-alldata.csv",
    "ua_county.xlsx": "https://www2.census.gov/geo/docs/reference/ua/2020_UA_COUNTY.xlsx",
    "ua_county_rel.txt": "https://www2.census.gov/geo/docs/maps-data/data/rel2020/ua/tab20_ua20_county20_natl.txt",
    "gaz.zip": "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_counties_national.zip",
    "usgs2015.csv": "https://www.sciencebase.gov/catalog/file/get/5af3311be4b0da30c1b245d8?f=__disk__eb%2F74%2Feb%2Feb74ebb41169c76aaf374990bd5a71cac82604c1",
    "ntd_agency.csv": "https://data.transportation.gov/resource/wwem-ata9.csv?$limit=50000",
}

NATIONAL_TWH = {
    "streetlight": 29.6,    # DOE 2020 LED Adoption Report: 282 TBtu source energy, 2018 roadway; 9.52 TBtu/TWh
    "traffic_signal": 1.0,  # assumption: ~330k signalized intersections x ~3 MWh/yr
    "water_supply": 39.2,   # EPRI/WRF 2013, public drinking water systems
    "wastewater": 30.2,     # EPRI/WRF 2013, municipal wastewater treatment
}
"""National anchors (TWh/yr)"""

CONVEYANCE_GWH = {"SWP":7324.0,"CVP":1175.0,"CRA":2200.0,"CAP":2500.0}
"""Bulk conveyance project totals (GWh/yr)"""

CONVEYANCE_RETAIL = {"CVP"}
"""Projects whose pumping is in EIA-861 retail sales (CVP via WAPA)"""

CBECS_REGION_BKWH = pd.DataFrame({
    "public_assembly": [11,22,41,14],
    "public_order_safety": [np.nan,np.nan,11,4],
    "religious_worship": [3,6,14,4],
    },index=["Northeast","Midwest","South","West"])
"""CBECS 2018 Table C15 electricity by public-service activity and region (billion kWh; NaN = suppressed).
The non-public activities outside ComStock (service, other, vacant) belong to `loads.commercial`
(DESIGN.md decision 8)."""

CBECS_NATIONAL_TBTU = {"public_assembly":298,"public_order_safety":73,"religious_worship":91}
"""CBECS 2018 Table C13 national site electricity (trillion Btu), used to fill suppressed cells"""

ABBR = {'Alabama':'AL','Arizona':'AZ','Arkansas':'AR','California':'CA','Colorado':'CO','Connecticut':'CT',
    'Delaware':'DE','District of Columbia':'DC','Florida':'FL','Georgia':'GA','Idaho':'ID','Illinois':'IL',
    'Indiana':'IN','Iowa':'IA','Kansas':'KS','Kentucky':'KY','Louisiana':'LA','Maine':'ME','Maryland':'MD',
    'Massachusetts':'MA','Michigan':'MI','Minnesota':'MN','Mississippi':'MS','Missouri':'MO','Montana':'MT',
    'Nebraska':'NE','Nevada':'NV','New Hampshire':'NH','New Jersey':'NJ','New Mexico':'NM','New York':'NY',
    'North Carolina':'NC','North Dakota':'ND','Ohio':'OH','Oklahoma':'OK','Oregon':'OR','Pennsylvania':'PA',
    'Rhode Island':'RI','South Carolina':'SC','South Dakota':'SD','Tennessee':'TN','Texas':'TX','Utah':'UT',
    'Vermont':'VT','Virginia':'VA','Washington':'WA','West Virginia':'WV','Wisconsin':'WI','Wyoming':'WY'}

REGIONS = {
    "Northeast": "CT ME MA NH RI VT NJ NY PA",
    "Midwest": "IL IN MI OH WI IA KS MN MO NE ND SD",
    "South": "DE DC FL GA MD NC SC VA WV AL KY MS TN AR LA OK TX",
    "West": "AZ CO ID MT NV NM UT WY CA OR WA",
    }

def _get(name,refresh=False):
    """@private Download an input into the build cache and return its path"""
    os.makedirs(CACHE,exist_ok=True)
    path = os.path.join(CACHE,name)
    if refresh or not os.path.exists(path):
        with urllib.request.urlopen(SOURCES[name],timeout=300) as response, open(path,"wb") as fh:
            fh.write(response.read())
    return path

def plant_table() -> pd.DataFrame:
    """Conveyance pumping plants with their annual energy and capacity

    Each project total (`CONVEYANCE_GWH`) is split over its plants by
    `share`. A plant with a capacity must be able to pump its energy at that
    capacity in a year (DESIGN.md decision 14).
    """
    plants = pd.read_csv(os.path.join(HERE,"plants.csv"),dtype={"fips":str})
    plants["GWh"] = plants.groupby("project").share.transform(lambda s: s / s.sum()) \
        * plants.project.map(CONVEYANCE_GWH)
    plants["category"] = np.where(plants.project.isin(CONVEYANCE_RETAIL),
        "conveyance_retail","conveyance_wholesale")
    plants["county"] = plants.county.str.replace(" County","",regex=False)
    over = plants[plants.GWh * 1e3 > plants.capacity_MW * 8760]
    if len(over):
        raise ValueError(f"plants use more energy than their capacity allows: {over.plant.tolist()}")
    return plants[["project","plant","fips","county","category","GWh","capacity_MW","capacity_source"]]

def build(refresh:bool=False) -> pd.DataFrame:
    """Build the county table"""
    # counties: Census 2018 population estimates, CONUS + DC
    pop = pd.read_csv(_get("popest.csv",refresh),encoding="latin1",
        usecols=["SUMLEV","STATE","COUNTY","STNAME","CTYNAME","POPESTIMATE2018"])
    pop = pop[(pop.SUMLEV == 50) & ~pop.STATE.isin([2,15])].copy()
    pop["fips"] = pop.STATE.map("{:02d}".format) + pop.COUNTY.map("{:03d}".format)
    pop["ST"] = pop.STNAME.map(ABBR)
    c = pop.set_index("fips")[["ST","CTYNAME","POPESTIMATE2018"]].rename(
        columns={"CTYNAME":"county","POPESTIMATE2018":"pop2018"})
    region = {s:r for r,ss in REGIONS.items() for s in ss.split()}
    c["region"] = c.ST.map(region)

    # county names as `fips.Counties` spells them (and so as `loads` takes them)
    from fips import Counties # pylint: disable=import-outside-toplevel
    names = Counties().reset_index().set_index("FIPS").COUNTY
    assert c.index.isin(names.index).all(), "county not in fips.Counties"
    c["county"] = names.reindex(c.index)
    assert c.region.notna().all(), "unmapped state"

    # centroids (Census 2020 gazetteer internal points)
    with zipfile.ZipFile(_get("gaz.zip",refresh)) as zf:
        with zf.open(zf.namelist()[0]) as fh:
            gaz = pd.read_csv(fh,sep="\t",dtype={"GEOID":str})
    gaz.columns = [x.strip() for x in gaz.columns]
    gaz = gaz.set_index("GEOID")
    c["latitude"] = gaz.INTPTLAT.reindex(c.index)
    c["longitude"] = gaz.INTPTLONG.reindex(c.index)

    # urban and rural population (Census 2020)
    ua = pd.read_excel(_get("ua_county.xlsx",refresh))
    ua["fips"] = ua.STATE.map("{:02d}".format) + ua.COUNTY.map("{:03d}".format)
    ua = ua.set_index("fips")
    c["pop_urban2020"] = ua.POP_URB.reindex(c.index)
    c["pop_rural2020"] = ua.POP_RUR.reindex(c.index)

    # 2018 counties renamed by 2020 (Oglala Lakota is in both; listed for safety)
    for col in ["latitude","longitude","pop_urban2020","pop_rural2020"]:
        assert c[col].notna().all(), f"missing {col} for {list(c.index[c[col].isna()])}"

    # USGS 2015 public supply
    w = pd.read_csv(_get("usgs2015.csv",refresh),skiprows=1,dtype={"FIPS":str})
    w["FIPS"] = w.FIPS.str.zfill(5)
    keys = ["PS-Wtotl","PS-TOPop"]
    for k in keys:
        w[k] = pd.to_numeric(w[k],errors="coerce")
    w = w.set_index("FIPS").rename(index={"46113":"46102","51515":"51019"}).groupby(level=0)[keys].sum()
    c["ps_withdrawal_mgd"] = w["PS-Wtotl"].reindex(c.index).fillna(0)
    c["ps_pop_k"] = w["PS-TOPop"].reindex(c.index).fillna(c.pop2018 / 1e3 * 0.87)

    # street lighting, traffic signals
    weight = c.pop_urban2020 + 0.2 * c.pop_rural2020
    c["streetlight_GWh"] = NATIONAL_TWH["streetlight"] * 1e3 * weight / weight.sum()
    c["traffic_signal_GWh"] = NATIONAL_TWH["traffic_signal"] * 1e3 * c.pop_urban2020 / c.pop_urban2020.sum()

    # water supply where used: population served x state per-capita withdrawal
    percap = c.groupby("ST").ps_withdrawal_mgd.sum() / c.groupby("ST").ps_pop_k.sum()
    weight = c.ps_pop_k * c.ST.map(percap)
    c["water_supply_GWh"] = NATIONAL_TWH["water_supply"] * 1e3 * weight / weight.sum()

    # wastewater: public-supply population as sewered population
    c["wastewater_GWh"] = NATIONAL_TWH["wastewater"] * 1e3 * c.ps_pop_k / c.ps_pop_k.sum()

    # bulk conveyance pumping plants
    plants = plant_table()
    retail = plants.category == "conveyance_retail"
    c["conveyance_retail_GWh"] = plants[retail].groupby("fips").GWh.sum().reindex(c.index).fillna(0)
    c["conveyance_wholesale_GWh"] = plants[~retail].groupby("fips").GWh.sum().reindex(c.index).fillna(0)

    # electric transit (NTD 2023)
    ntd = pd.read_csv(_get("ntd_agency.csv",refresh))
    ntd = ntd[ntd.report_year == 2023].copy()
    ntd["kwh"] = ntd.sum_electric_propulsion_kwh.fillna(0) + ntd.sum_electric_battery_kwh.fillna(0)
    ntd = ntd[ntd.kwh > 0]
    rel = pd.read_csv(_get("ua_county_rel.txt",refresh),sep="|",dtype=str,encoding="utf-8-sig")
    rel = rel[rel.GEOID_UA_20.notna() & (rel.GEOID_UA_20 != "")].copy()
    rel["fips"] = rel.GEOID_COUNTY_20
    density = (ua.POP_URB / ua.ALAND_URB.replace(0,np.nan)).fillna(0)
    rel["popest"] = pd.to_numeric(rel.AREALAND_PART) * rel.fips.map(density).fillna(0)
    rel["ST"] = rel.fips.map(c.ST)
    transit = pd.Series(0.0,index=c.index)
    for row in ntd.itertuples():
        if pd.isna(row.max_uace_code):
            continue
        parts = rel[rel.GEOID_UA_20 == f"{int(row.max_uace_code):05d}"]
        if row.max_state != "DC": # WMATA is the one multi-state compact
            instate = parts[parts.ST == row.max_state]
            parts = instate if len(instate) else parts
        parts = parts[parts.fips.isin(c.index)]
        if parts.popest.sum() <= 0:
            continue
        share = parts.groupby("fips").popest.sum()
        transit = transit.add(share / share.sum() * row.kwh / 1e6,fill_value=0)
    c["transit_GWh"] = transit.reindex(c.index).fillna(0)

    # CBECS public-service building activities (outside ComStock)
    cb = CBECS_REGION_BKWH.copy()
    rpop = c.groupby("region").pop2018.sum()
    for k,tbtu in CBECS_NATIONAL_TBTU.items():
        missing = cb[k].isna()
        if missing.any():
            rest = tbtu / 3.412 - cb.loc[~missing,k].sum()
            cb.loc[missing,k] = rest * rpop[missing] / rpop[missing].sum()
        c[f"{k}_GWh"] = c.region.map(cb[k]) * 1e3 * c.pop2018 / c.region.map(rpop)

    return c.round(6)

if __name__ == "__main__":
    table = plant_table()
    table.to_csv(PLANTS,index=False,float_format="%.6g")
    if "--plants" not in sys.argv:
        result = build(refresh="--refresh" in sys.argv)
        result.to_csv(OUTPUT,float_format="%.6g")
        print(json.dumps({"counties":len(result),"output":OUTPUT}))
    print(json.dumps({"plants":len(table),"output":PLANTS}))
