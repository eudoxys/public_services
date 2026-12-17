"""Load categories

Each category is one kind of load that `loads` does not model. `CATEGORIES`
gives, for each, its group, the EIA sector its sales are reported in,
whether it is in EIA-861 retail sales, its national (or project) annual
energy in this package, and its source.

Groups:

  - `public`: public services served at retail (`PUBLIC`)
  - `commercial_gap`: commercial building activities outside ComStock's 14
    prototypes that are not public services (`COMMERCIAL_GAP`)
  - `wholesale`: bulk water conveyance pumping bought at wholesale, outside
    EIA-861 retail sales (`WHOLESALE`)

Example
-------

    from public_services.categories import CATEGORIES, PUBLIC
    print(PUBLIC)
    print(CATEGORIES["streetlight"]["sector"])

which outputs

    ['streetlight', 'traffic_signal', 'water_supply', 'wastewater', 'conveyance_retail', 'transit', 'public_assembly', 'public_order_safety', 'religious_worship']
    commercial
"""

CATEGORIES = {
    "streetlight": {
        "group": "public", "sector": "commercial", "retail": True, "TWh": 29.6,
        "description": "street and highway lighting",
        "source": "DOE 2020 LED Adoption Report (roadway, 2018)",
        "key": "urban population + 0.2 x rural population",
        },
    "traffic_signal": {
        "group": "public", "sector": "commercial", "retail": True, "TWh": 1.0,
        "description": "traffic signals and controllers",
        "source": "assumption: ~330,000 signalized intersections x ~3 MWh/yr",
        "key": "urban population",
        },
    "water_supply": {
        "group": "public", "sector": "commercial/industrial", "retail": True, "TWh": 39.2,
        "description": "drinking-water pumping, treatment and distribution",
        "source": "EPRI/WRF 2013",
        "key": "public-supply population x state per-capita withdrawal (USGS 2015)",
        },
    "wastewater": {
        "group": "public", "sector": "commercial/industrial", "retail": True, "TWh": 30.2,
        "description": "municipal wastewater treatment",
        "source": "EPRI/WRF 2013",
        "key": "public-supply population (USGS 2015) as sewered population",
        },
    "conveyance_retail": {
        "group": "public", "sector": "retail via WAPA", "retail": True, "TWh": 1.175,
        "description": "Central Valley Project pumping (project use)",
        "source": "USBR Central Valley Operations project-use forecast",
        "key": "pumping-plant location",
        },
    "transit": {
        "group": "public", "sector": "transportation", "retail": True, "TWh": 6.1,
        "description": "electric transit propulsion and battery charging",
        "source": "FTA National Transit Database 2023, by agency",
        "key": "agency urbanized area, counties in the agency's state",
        },
    "public_assembly": {
        "group": "public", "sector": "commercial", "retail": True, "TWh": 88.0,
        "description": "public assembly buildings",
        "source": "CBECS 2018 Tables C13, C15",
        "key": "census-region total by population",
        },
    "public_order_safety": {
        "group": "public", "sector": "commercial", "retail": True, "TWh": 21.4,
        "description": "police, fire, jails and courts",
        "source": "CBECS 2018 Tables C13, C15",
        "key": "census-region total by population",
        },
    "religious_worship": {
        "group": "public", "sector": "commercial", "retail": True, "TWh": 27.0,
        "description": "religious worship buildings",
        "source": "CBECS 2018 Tables C13, C15",
        "key": "census-region total by population",
        },
    "service": {
        "group": "commercial_gap", "sector": "commercial", "retail": True, "TWh": 44.0,
        "description": "service buildings (repair, personal services)",
        "source": "CBECS 2018 Tables C13, C15",
        "key": "census-region total by population",
        },
    "other_bldg": {
        "group": "commercial_gap", "sector": "commercial", "retail": True, "TWh": 69.0,
        "description": "other buildings (laboratories, hangars, etc.)",
        "source": "CBECS 2018 Tables C13, C15",
        "key": "census-region total by population",
        },
    "vacant": {
        "group": "commercial_gap", "sector": "commercial", "retail": True, "TWh": 4.7,
        "description": "vacant buildings",
        "source": "CBECS 2018 Tables C13, C15",
        "key": "census-region total by population",
        },
    "conveyance_wholesale": {
        "group": "wholesale", "sector": "wholesale", "retail": False, "TWh": 12.024,
        "description": "State Water Project, Central Arizona Project and Colorado River Aqueduct pumping",
        "source": "CWC/DWR 2019, CAP, MWD",
        "key": "pumping-plant location x lift",
        },
    }
"""Load categories and their properties"""

PUBLIC = [x for x,y in CATEGORIES.items() if y["group"] == "public"]
"""Public services served at retail (the `PublicServices` default)"""

COMMERCIAL_GAP = [x for x,y in CATEGORIES.items() if y["group"] == "commercial_gap"]
"""Non-public commercial building activities outside ComStock"""

WHOLESALE = [x for x,y in CATEGORIES.items() if y["group"] == "wholesale"]
"""Loads bought at wholesale, outside EIA-861 retail sales"""
