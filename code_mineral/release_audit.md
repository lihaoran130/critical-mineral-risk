# Release audit

## Scope

This release was prepared from the author-provided read-only source directory. The source files were copied to a separate release directory. No source file was moved, deleted or overwritten.

## Analysis-script provenance

| Release file | Source file |
|---|---|
| `01_prepare_trade_data.py` | `1EXCEL拆分.py` |
| `02_calculate_country_vulnerability.py` | `2国家易损风险新.py` |
| `03_merge_country_risk.py` | `3国家风险汇总.py` |
| `04_standardize_country_risk.py` | `4国家标准化风险计算.py` |
| `05_calculate_mineral_risk.py` | `5矿产风险计算.py` |
| `06_merge_mineral_risk.py` | `6矿产风险汇总.py` |
| `07_calculate_trade_network_metrics.py` | `7关键矿产贸易量网络指标.py` |
| `08_merge_trade_and_risk.py` | `8合并贸易量和风险数据.py` |
| `09_identify_major_trading_countries.py` | `9主要进出口国.py` |
| `10_calculate_industry_risk.py` | `10产业风险.py` |
| `11_calculate_country_industry_risk.py` | `11国家产业风险数据.py` |
| `12_extract_major_country_mineral_risk.py` | `12主要国家矿产风险.py` |
| `13_extract_high_risk_country_minerals.py` | `13高风险国家各矿产情况.py` |
| `14_extract_industry_mineral_risk.py` | `14产业所需矿产风险.py` |
| `15_simulate_cmsd1.py` | `15情景模拟1new8算数平均-分母不变.py` |
| `16_simulate_cmsd2.py` | `15情景模拟2new7-算数平均-分母不变.py` |
| `17_simulate_cmsd3.py` | `15情景模拟3new5-分母不变-算数平均.py` |
| `18_simulate_cmsd4.py` | `15情景模拟4new5-算数平均-分母不变.py` |

## Figure-script provenance

| Release file | Source file |
|---|---|
| `figure_1a.py` | `图1a2.py` |
| `figure_1b.py` | `图1b3.py` |
| `supplementary_mineral_risk_evolution.py` | `图1附图矿产风险演变.py` |
| `figure_2.py` | `图2产业风险-10-桑基图4.py` |
| `figure_3.py` | `图3国家产业风险热力图6，合并分等级6.py` |
| `figure_4.py` | `图4总的图2.py` |
| `figure_5.R` | `图5总图.R` |
| `supplementary_figure_3.py` | `附图3主要高风险国家的关键矿产风险构成2.py` |

## Changes made for release

- Renamed scripts to stable English filenames.
- Replaced personal drive-letter paths with repository-relative `data/` and `outputs/` locations.
- Repaired corrupted path strings in the R figure script.
- Standardized supply-disruption labels as `CMSD1` through `CMSD4`.
- Added environment, license, citation, data-access and execution documentation.
- Preserved the calculation and plotting bodies apart from path and scenario-label changes.

## Verification

- SHA-256 manifests: `SOURCE_SHA256SUMS` records the 26 source scripts and `SHA256SUMS` records the 26 released scripts.
- Python syntax compilation: required for all Python files.
- Absolute Windows path scan: no matches permitted in release code.
- Legacy `SSP` terminology scan: no matches permitted in release code.
- Repository contract tests: required to pass using Python's standard-library `unittest`.
- Data inventory scan: research spreadsheets, geographic data and generated figures are prohibited from the archive.

Numerical and end-to-end verification is not claimed because licensed and third-party research data are intentionally absent.
Rscript was not available in the verification environment, so `figure_5.R` received static path, dependency and encoding review but was not parsed or executed.

## Required author actions before public upload

1. Replace the collective author entry in `CITATION.cff` with the final author names and available ORCID identifiers.
2. Create the GitHub repository and replace the bracketed GitHub address in `CODE_AVAILABILITY.md`.
3. Publish release `v1.0.0`, archive it through Zenodo and replace the bracketed DOI.
4. Confirm that every redistributed auxiliary mapping or geographic file is covered by an appropriate license before adding it.
