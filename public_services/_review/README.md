Review
------

Notebooks for eyeballing the package's output. They use only the public API
and the checked-in data: no downloads.

From the repository root:

	python3 -m venv .venv
	. .venv/bin/activate
	python3 -m pip install --upgrade pip
	pip install -e . marimo matplotlib
	marimo run public_services/_review/review.py

Use `marimo edit` instead of `marimo run` to change a notebook. `marimo` and
`matplotlib` are needed only here; they are not package dependencies.

review.py
---------

Hourly public-service load of a state, or one county in it, for any year.

- **State**, **County** (default: all counties in the state, summed) and
  **Year** (the hourly index; annual energy is the same in every year).
- **Columns by**: `category` (the 10 categories), `service group`
  (`PublicServices.GROUPS`) or `loads sector` (`PublicServices.SECTORS`).
- **Columns**: multiselect of which columns to plot; each keeps its color
  when others are removed.
- **Resolution**: hourly, or the daily, weekly or monthly mean MW.
- **Stack**: stacked areas (on) or overlaid lines (off).

Below the plot, a table gives the annual energy of each selected column from
`Annual` and from the sum of the hourly values (they should agree to
rounding), with the mean and peak hourly MW. The hourly values are in a
collapsed table at the end.

A state takes a few seconds to build the first time (Texas, 254 counties,
about 4 s); the last 16 selections are kept in memory.
