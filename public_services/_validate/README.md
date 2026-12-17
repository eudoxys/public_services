Validation
----------

No validation has been run yet. This file records what is planned.

## County annual energy

Question: do the county estimates explain the difference between EIA sales
and the `loads` model?

The state-level comparison for the 13 states `loads` has modeled is in
`public_services/data/state_gap_coverage.csv` (built by
`_build/build_gap.py`) and summarized in the package documentation. No
pass/fail threshold has been set.

### Known gaps

- EIA reports sales by state, not county, so county estimates are not
  checked directly. Planned reference: California Energy Commission county
  consumption by sector.
- `loads` is above EIA in CA, SD and ID, so the gap there cannot test these
  loads.

## Hourly shapes

Question: do the assumed schedules match metered loads of each service?
Candidate references: municipal street-lighting and water/wastewater utility
interval data, NTD or agency traction-power data. Not started.
