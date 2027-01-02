# Data

- [x] County table of annual public-service energy for CONUS + DC (see `public_services/data/county_public_loads.csv`)

- [x] Comparison with EIA and `loads` for the 13 modeled states (see `public_services/data/state_gap_coverage.csv`)

- [ ] Comparison for the other 35 states + DC, once `loads` has their county energy

- [ ] Wastewater from EPA CWNS 2022 plant flow and treatment level instead of population

- [ ] Street-lighting anchor reconciled between DOE 2015 LMC and the 2020 LED Adoption Report

# Package

- [x] `Annual`, `PublicServices`, hourly shapes, CLI (see `public_services`)

- [x] Settle `DESIGN.md` open questions (decisions 8–13)

- [x] `year` argument and `loads` sector columns (`PublicServices.SECTORS`)

- [x] Limit conveyance pumping to plant capacity (Mark Wilmer, Bouse Hills + Little Harquahala; DESIGN.md decision 14, #4)

- [ ] Capacities of the other conveyance plants (CAP Hassayampa to Snyder Hill, SWP, CVP, CRA), and a check of the CAP split over plants

- [ ] Validation of shapes against metered data (`public_services/_validate/`)

- [ ] Fold into `loads.Total` commercial and transportation sectors (`eudoxys/loads` PR, `DESIGN.md` decision 12)
