from pathlib import Path

import pandas as pd


RESULT_BASE = Path(
    "data/processed"
)
RISK_FILE = RESULT_BASE / "矿产风险汇总-合并标准化.csv"
OUTPUT_FILE = RESULT_BASE / "贸易量风险合并结果-合并标准化.xlsx"
YEAR_START = 2000
YEAR_END = 2023

MINERAL_NAMES = {
    2606: "Al",
    2603: "Cu",
    2601: "Fe",
    2607: "Pb",
    2846: "RE",
    2602: "Mn",
    2604: "Ni",
    250510: "Si",
    2608: "Zn",
    2610: "Cr",
    2605: "Co",
    8112: "Ga+",
    2504: "Gr",
    283691: "Li",
    2613: "Mo",
    8107: "Cd",
    280490: "Se",
    261610: "Ag",
    280450: "Te",
    2609: "Sn",
    2614: "Ti",
}


def build_import_totals(result_base, mineral_codes, year_start, year_end):
    """直接从年度贸易文件汇总矿产—年份进口量，不依赖脚本7。"""
    rows = []
    root = Path(result_base)
    for mineral_hs in mineral_codes:
        mineral_folder = root / str(mineral_hs)
        if not mineral_folder.exists():
            raise FileNotFoundError(f"矿产年度目录不存在: {mineral_folder}")

        for filepath in mineral_folder.glob("*.xlsx"):
            try:
                year = int(filepath.stem)
            except ValueError:
                continue
            if not year_start <= year <= year_end:
                continue

            trade = pd.read_excel(filepath)
            required = {"TradeFlowName", "Quantity"}
            missing = sorted(required.difference(trade.columns))
            if missing:
                raise ValueError(
                    f"{filepath} 缺少必要列: {', '.join(missing)}"
                )
            quantity = pd.to_numeric(trade["Quantity"], errors="coerce")
            import_mask = (
                trade["TradeFlowName"].astype(str).str.strip().str.casefold().eq("import")
                & quantity.gt(0)
            )
            rows.append({
                "year": year,
                "MineralHS": int(mineral_hs),
                "Import": quantity[import_mask].sum(),
            })

    result = pd.DataFrame(rows, columns=["year", "MineralHS", "Import"])
    return result.sort_values(["year", "MineralHS"], kind="mergesort").reset_index(drop=True)


def build_final_table(risk_data, import_totals, mineral_names):
    """合并风险、进口量和矿产名称，并验证矿产—年份没有遗漏。"""
    required_risk = {"year", "MineralHS", "MC", "MV"}
    missing_risk = sorted(required_risk.difference(risk_data.columns))
    if missing_risk:
        raise ValueError(f"风险汇总缺少必要列: {', '.join(missing_risk)}")

    risk = risk_data.copy()
    imports = import_totals.copy()
    risk["year"] = pd.to_numeric(risk["year"], errors="raise").astype(int)
    risk["MineralHS"] = pd.to_numeric(risk["MineralHS"], errors="raise").astype(int)
    imports["year"] = pd.to_numeric(imports["year"], errors="raise").astype(int)
    imports["MineralHS"] = pd.to_numeric(
        imports["MineralHS"], errors="raise"
    ).astype(int)

    if risk.duplicated(["year", "MineralHS"]).any():
        raise ValueError("风险汇总存在重复的 year—MineralHS 记录")
    if imports.duplicated(["year", "MineralHS"]).any():
        raise ValueError("进口量数据存在重复的 year—MineralHS 记录")

    merged = risk.merge(
        imports,
        on=["year", "MineralHS"],
        how="left",
        validate="one_to_one",
    )
    missing_import = merged[merged["Import"].isna()][["year", "MineralHS"]]
    if not missing_import.empty:
        preview = missing_import.head(10).to_dict("records")
        raise ValueError(f"以下矿产—年份缺少进口量 Import: {preview}")

    merged["RISKnew"] = (merged["MC"] + merged["MV"]) / 2
    merged = merged.drop(columns=["RISK"], errors="ignore")
    merged["Mineral"] = merged["MineralHS"].map(mineral_names)
    missing_names = sorted(merged.loc[merged["Mineral"].isna(), "MineralHS"].unique())
    if missing_names:
        raise ValueError(f"以下MineralHS缺少矿产名称映射: {missing_names}")
    return merged.sort_values(["year", "MineralHS"], kind="mergesort").reset_index(drop=True)


def main():
    risk_data = pd.read_csv(RISK_FILE)
    import_totals = build_import_totals(
        RESULT_BASE,
        MINERAL_NAMES.keys(),
        YEAR_START,
        YEAR_END,
    )
    final_table = build_final_table(risk_data, import_totals, MINERAL_NAMES)

    expected_rows = len(MINERAL_NAMES) * (YEAR_END - YEAR_START + 1)
    if len(final_table) != expected_rows:
        raise ValueError(
            f"最终总表应有{expected_rows}行，实际为{len(final_table)}行"
        )
    final_table.to_excel(OUTPUT_FILE, index=False, engine="openpyxl")
    print(f"合并完成：{len(final_table)}行，已保存至：{OUTPUT_FILE}")


if __name__ == "__main__":
    main()
