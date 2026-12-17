"""Load categories

Each category is one public-service load that `loads` does not model.
`CATEGORIES` gives, for each, the `loads` sector it is folded into
(`commercial` or `transportation`, by EIA sector; DESIGN.md decision 12),
whether it is in EIA-861 retail sales, its national (or project) annual
energy in this package, and its source.

Lists:

  - `PUBLIC`: every category (the `PublicServices` default, which includes
    the wholesale conveyance pumping; DESIGN.md decision 10)
  - `RETAIL`: the categories in EIA-861 retail sales
  - `WHOLESALE`: the categories bought at wholesale, outside EIA-861 retail
    sales but inside EIA-930 balancing-authority demand
  - `SECTORS`: `{loads sector: [category,...]}`

The non-public commercial building activities outside ComStock (CBECS
service, other and vacant buildings, about 118 TWh/yr nationally) are not
here: they belong to `loads.commercial` (DESIGN.md decision 8).

Example
-------

    from public_services.categories import WHOLESALE, SECTORS
    print(WHOLESALE)
    print(SECTORS["transportation"])

which outputs

    ['conveyance_wholesale']
    ['transit']
"""

CATEGORIES = {
    "streetlight": {
        "sector": "commercial", "retail": True, "TWh": 29.6,
        "description": "street and highway lighting",
        "source": "DOE 2020 LED Adoption Report (roadway, 2018)",
        "key": "urban population + 0.2 x rural population",
        },
    "traffic_signal": {
        "sector": "commercial", "retail": True, "TWh": 1.0,
        "description": "traffic signals and controllers",
        "source": "assumption: ~330,000 signalized intersections x ~3 MWh/yr",
        "key": "urban population",
        },
    "water_supply": {
        "sector": "commercial", "retail": True, "TWh": 39.2,
        "description": "drinking-water pumping, treatment and distribution",
        "source": "EPRI/WRF 2013",
        "key": "public-supply population x state per-capita withdrawal (USGS 2015)",
        },
    "wastewater": {
        "sector": "commercial", "retail": True, "TWh": 30.2,
        "description": "municipal wastewater treatment",
        "source": "EPRI/WRF 2013",
        "key": "public-supply population (USGS 2015) as sewered population",
        },
    "conveyance_retail": {
        "sector": "commercial", "retail": True, "TWh": 1.175,
        "description": "Central Valley Project pumping (project use)",
        "source": "USBR Central Valley Operations project-use forecast",
        "key": "pumping-plant location",
        },
    "transit": {
        "sector": "transportation", "retail": True, "TWh": 6.1,
        "description": "electric transit propulsion and battery charging",
        "source": "FTA National Transit Database 2023, by agency",
        "key": "agency urbanized area, counties in the agency's state",
        },
    "public_assembly": {
        "sector": "commercial", "retail": True, "TWh": 88.0,
        "description": "public assembly buildings",
        "source": "CBECS 2018 Tables C13, C15",
        "key": "census-region total by population",
        },
    "public_order_safety": {
        "sector": "commercial", "retail": True, "TWh": 21.4,
        "description": "police, fire, jails and courts",
        "source": "CBECS 2018 Tables C13, C15",
        "key": "census-region total by population",
        },
    "religious_worship": {
        "sector": "commercial", "retail": True, "TWh": 27.0,
        "description": "religious worship buildings",
        "source": "CBECS 2018 Tables C13, C15",
        "key": "census-region total by population",
        },
    "conveyance_wholesale": {
        "sector": "commercial", "retail": False, "TWh": 12.024,
        "description": "State Water Project, Central Arizona Project and Colorado River Aqueduct pumping",
        "source": "CWC/DWR 2019, CAP, MWD",
        "key": "pumping-plant location x lift",
        },
    }
"""Load categories and their properties"""

PUBLIC = list(CATEGORIES)
"""All public-service categories (the `PublicServices` default)"""

RETAIL = [x for x,y in CATEGORIES.items() if y["retail"]]
"""Categories in EIA-861 retail sales"""

WHOLESALE = [x for x,y in CATEGORIES.items() if not y["retail"]]
"""Categories bought at wholesale, outside EIA-861 retail sales"""

SECTORS = {sector:[x for x,y in CATEGORIES.items() if y["sector"] == sector]
    for sector in ("commercial","transportation")}
"""Categories by the `loads` sector they are folded into"""
