[![Validation](https://github.com/eudoxys/public_services/actions/workflows/validate.yaml/badge.svg)](https://github.com/eudoxys/public_services/actions/workflows/validate.yaml)
[![Documentation](https://github.com/eudoxys/public_services/actions/workflows/deploy-pages.yaml/badge.svg)](https://github.com/eudoxys/public_services/actions/workflows/deploy-pages.yaml)
[![Coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fwww.eudoxys.com%2Fpublic_services%2Fcoverage%2Fbadge.json)](https://www.eudoxys.com/public_services/coverage/)

County-level public-service electric loads for the eudoxys loads package

`public_services` supplies the county public-service loads that [`loads`](https://github.com/eudoxys/loads) does not model: street and highway lighting, traffic signals, drinking water, wastewater, bulk water conveyance pumping, electric transit, and public buildings. It covers the 3,108 counties of the contiguous US and DC on the `loads` 2018 basis, as annual energy by category (`Annual`) and as hourly load for any year in the `loads.commercial.Commercial` columns (`PublicServices`), with optional columns for the `loads` commercial and transportation sectors it folds into. The package documentation lists each category's source, allocation key and hourly shape, and compares the totals with EIA retail sales and `loads`.

# Documentation

See https://www.eudoxys.com/public_services

# Installation

Install using Eudoxys Package Manager:

    pip install --upgrade git+https://github.com/eudoxys/epm
    epm install public_services

Install using `pip`:

    pip install git+https://github.com/eudoxys/public_services

# Maintenance

## Update docs

    make docs

## Run tests

    pip install -e . pytest
    pytest

The tests are offline and take about a second; see
[`public_services/_test/README.md`](public_services/_test/README.md).

## Data build

The package uses no cache. The curated tables in `public_services/data/` are
rebuilt by the scripts in [`public_services/_build/`](public_services/_build/README.md).

# Examples

## Command line

    public_services annual -S CA -C Alameda -c retail

    public_services print -S CA -C Alameda -Y 2020 -g -s -o alameda.csv

## Python

    from public_services import PublicServices
    print(PublicServices("CA","Alameda"))

outputs

                               elec_baseload_MW  ...  nonelec_total_MW
    timestamp                                    ...
    2018-01-01 00:00:00+00:00          194.7031  ...               0.0
    2018-01-01 01:00:00+00:00          240.3610  ...               0.0
    ...                                     ...  ...               ...
    2018-12-31 23:00:00+00:00          198.4186  ...               0.0

    [8760 rows x 10 columns]

Conveyance pumping plants with a known capacity (the CAP Mark Wilmer plant,
300 MW, and the Bouse Hills and Little Harquahala plants, 68 MW, in La Paz
County AZ) are limited to it hour by hour, with the monthly energy kept;
`PublicServices(...,capacity=False)` gives the unlimited shape.
