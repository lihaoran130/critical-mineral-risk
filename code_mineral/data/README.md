# Inputs for reproduction

Provide these files relative to the repository root:

| Location | Input |
|---|---|
| `data/raw/wits/` | WITS ZIP exports of UN Comtrade HS 1996 trade data for 2000–2023 |
| `data/raw/ICRG.xlsx` | Licensed ICRG workbook, including the sheet `2000-2020ICRG` |
| `data/raw/country_capital_distances.txt` | Bilateral capital-distance table |
| `data/raw/policy_scenarios.xlsx` | Policy and capacity inputs used by the scenario simulations |
| `data/raw/country_codes.xlsx` | Country ISO3 mapping for Figure 3 |
| `data/raw/world_boundaries/world.geojson` | Country polygons for Figure 3 |
| `data/raw/world_boundaries/borders.geojson` | Boundary lines for Figure 3 |
| `data/raw/circle_flags/flags/` | Circle Flags assets for Figure 5 |

Stage 00 writes `data/processed/贸易数据总.csv`. To begin from that CSV, run the pipeline at its default start (01). Its exact required columns and HS codes are declared in stages 00 and 01. Intermediate tables are written to `data/processed/`, and plots to `outputs/figures/`. Run `python figure4_5_trade_shares.py` after the pipeline to export the Figure 4 and 5 trade-share workbook.
