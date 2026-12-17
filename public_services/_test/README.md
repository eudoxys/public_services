Testing
-------

From the repository root:

	python3 -m venv .venv
	. .venv/bin/activate
	python3 -m pip install --upgrade pip
	pip install -e . pytest
	pytest

No credentials and no downloads: every test reads the checked-in
`public_services/data/` tables. The whole suite runs in about a second.

Environment variables: none used (the package has no cache;
`PUBLIC_SERVICES_CACHEDIR` in `conftest.py` is kept from the template and has
no effect).

test_cli.py
-----------

The package imports and reports a version; the CLI handles `--help`,
`--version`, an unknown command, `annual` (with `-c retail`), `print` (with
`-Y 2020 -g -s -o`) and a missing county.

	pytest public_services/_test/test_cli.py

test_annual.py
--------------

The county table covers 3,108 counties in 48 states + DC with no gaps or
negative values; each category sums to its documented national total
(`CATEGORIES[...]["TWh"]`, within 1%); state, county and FIPS selections
agree; county names follow `fips.Counties`; bad locations raise.

	pytest public_services/_test/test_annual.py

test_shapes.py
--------------

Every category's shape is nonnegative with mean 1 on the 2018 index; street
lights are off at local noon, on at local midnight, and lit longer in
December than in June; transit runs less on weekends; bad categories and
naive indexes are rejected.

	pytest public_services/_test/test_shapes.py

test_public.py
--------------

`PublicServices` for Alameda CA: 8760 UTC rows with the `Commercial`
columns, nonnegative; `elec_total_MW` invariants and zero columns; service
groups and `loads` sectors each sum to the total; the default is every
category; annual energy equals the `Annual` total for several category sets
and for 2018, 2020 (8784 h) and 2023; shapes follow the calendar; a supplied
`loadshape` replaces the built-in one; bad arguments raise; `makeargs`
filters arguments.

	pytest public_services/_test/test_public.py
