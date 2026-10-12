# Data requirements

The repository intentionally contains no research data. Place source files in `data/raw/` and generated intermediate files in `data/processed/`. Do not commit licensed or third-party data unless their terms explicitly permit redistribution.

## Required source data

| Expected file or directory | Source and access | Required content | Main consumers |
|---|---|---|---|
| `data/raw/trade_data_master.xlsx` | UN Comtrade; download under its terms | Reporter/importer, partner/exporter, year, HS code and trade quantity/value fields used by the source scripts | stages 01-09 |
| `data/raw/ICRG.xlsx` | International Country Risk Guide, The PRS Group; licensed access | worksheet `2000-2020ICRG` and country-year risk fields referenced by the scripts | stages 02 and 15-18 |
| `data/raw/country_capital_distances.txt` | Author-compiled inter-capital distance table | country-pair identifiers and geographic distance | stages 02 and 15-18 |
| `data/raw/policy_scenarios.xlsx` | Author-compiled policy/scenario inputs | worksheet `2022` and variables referenced in CMSD1 | stage 15 |
| `data/raw/hs_mineral_mapping.xlsx` | Author-compiled HS-mineral concordance | `MineralHS` and `Mineral` | stages 08 and figure scripts |
| `data/raw/country_codes.xlsx` | Source trade-data country identifiers | country or area names and ISO3 codes | map figures |
| `data/raw/world_boundaries/` | User-supplied geographic boundaries | `全球.geojson` and `全球国界.geojson`, or equivalent files after updating figure 3 | figure 3 |
| `data/raw/circle_flags/flags/` | Circle Flags project or equivalent licensed flag assets | SVG flags named by lower-case country code | figure 5 |

## Processed-data convention

The released scripts preserve the filenames expected by the original workflow. Stages 01-18 populate `data/processed/` with mineral-specific workbooks, standardized country-risk files, merged risk tables, industry-risk tables and CMSD scenario outputs. Figure scripts read those products from the same directory.

Because several inputs are licensed or author-compiled, this repository cannot be executed end to end until the user supplies them. Missing-data errors should be resolved by obtaining the source dataset rather than replacing it with invented values.
