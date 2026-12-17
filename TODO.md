# Data

- [x] County table of annual public-service energy for CONUS + DC (see `public_services/data/county_public_loads.csv`)

- [x] Comparison with EIA and `loads` for the 13 modeled states (see `public_services/data/state_gap_coverage.csv`)

- [ ] Comparison for the other 35 states + DC, once `loads` has their county energy

- [ ] Wastewater from EPA CWNS 2022 plant flow and treatment level instead of population

- [ ] Street-lighting anchor reconciled between DOE 2015 LMC and the 2020 LED Adoption Report

# Package

- [x] `Annual`, `PublicServices`, hourly shapes, CLI (see `public_services`)

- [ ] Settle `DESIGN.md` open questions with the maintainer

- [ ] Validation of shapes against metered data (`public_services/_validate/`)

- [ ] Integration into `eudoxys/loads` (after the design is settled)
