from pathlib import Path

import pandas as pd


INPUT_FILE = Path(
    "data/processed/贸易数据总.csv"
)
OUTPUT_BASE = Path(
    "data/processed"
)
YEAR_START = 2000
YEAR_END = 2023
EXCLUDE_ISO3 = {"allcountry", "ATF", "FRE", "PSE", "OAS", "UNS", "EUN"}

# 键为后续程序沿用的矿产目录/产品组代码，值为本次下载的HS1996六位码。
MINERAL_CODE_GROUPS = {
    "2504": ("250410", "250490"),
    "250510": ("250510",),
    "2601": ("260111", "260112", "260120"),
    "2602": ("260200",),
    "2603": ("260300",),
    "2604": ("260400",),
    "2605": ("260500",),
    "2606": ("260600",),
    "2607": ("260700",),
    "2608": ("260800",),
    "2609": ("260900",),
    "2610": ("261000",),
    "2613": ("261310", "261390"),
    "2614": ("261400",),
    "261610": ("261610",),
    "280450": ("280450",),
    "280490": ("280490",),
    "283691": ("283691",),
    "2846": ("284610", "284690"),
    "8107": ("810710", "810790"),
    "8112": ("811230", "811291", "811299"),
}
SOURCE_TO_TARGET = {
    source_code: target_code
    for target_code, source_codes in MINERAL_CODE_GROUPS.items()
    for source_code in source_codes
}
REQUIRED_COLUMNS = {
    "ReporterISO3", "PartnerISO3", "ProductCode", "Year", "Quantity"
}


def load_trade_data(input_file=INPUT_FILE):
    """读取WITS下载合并表，并确保产品代码按字符串处理。"""
    input_path = Path(input_file)
    suffix = input_path.suffix.lower()
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(input_path, dtype={"ProductCode": str})
    if suffix == ".csv":
        try:
            return pd.read_csv(input_path, dtype={"ProductCode": str}, encoding="utf-8")
        except UnicodeDecodeError:
            return pd.read_csv(input_path, dtype={"ProductCode": str}, encoding="latin1")
    raise ValueError(f"不支持的输入文件格式: {suffix}")


def _normalize_product_code(series):
    return (
        series.astype("string")
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
        .str.zfill(6)
    )


def _validate_and_normalize(df):
    missing_columns = sorted(REQUIRED_COLUMNS.difference(df.columns))
    if missing_columns:
        raise ValueError(f"输入数据缺少必要列: {', '.join(missing_columns)}")

    data = df.copy()
    if "Nomenclature" in data.columns:
        nomenclatures = set(
            data["Nomenclature"].dropna().astype(str).str.strip().unique()
        )
        invalid = sorted(nomenclatures.difference({"H1"}))
        if invalid:
            raise ValueError(
                "本程序仅接受WITS中HS1996（Nomenclature=H1）数据；"
                f"发现其他版本: {', '.join(invalid)}"
            )

    data["ProductCode"] = _normalize_product_code(data["ProductCode"])
    data["Year"] = pd.to_numeric(data["Year"], errors="coerce")
    data["Quantity"] = pd.to_numeric(data["Quantity"], errors="coerce")
    if "TradeValue in 1000 USD" in data.columns:
        data["TradeValue in 1000 USD"] = pd.to_numeric(
            data["TradeValue in 1000 USD"], errors="coerce"
        )
    return data


def transform_trade_data(df):
    """筛选HS1996数据，并将29个六位码映射、汇总为21个共同产品组。"""
    data = _validate_and_normalize(df)
    data = data[
        data["Year"].between(YEAR_START, YEAR_END, inclusive="both")
        & data["Quantity"].notna()
        & ~data["ReporterISO3"].isin(EXCLUDE_ISO3)
        & ~data["PartnerISO3"].isin(EXCLUDE_ISO3)
        & data["ProductCode"].isin(SOURCE_TO_TARGET)
    ].copy()
    data["ProductCode"] = data["ProductCode"].map(SOURCE_TO_TARGET)

    identity_columns = [
        column
        for column in (
            "Nomenclature", "ReporterISO3", "ReporterName", "PartnerISO3",
            "PartnerName", "Year", "TradeFlowName", "TradeFlowCode", "ProductCode",
        )
        if column in data.columns
    ]
    aggregations = {"Quantity": "sum"}
    if "TradeValue in 1000 USD" in data.columns:
        aggregations["TradeValue in 1000 USD"] = "sum"

    sort_columns = [
        column
        for column in (
            "ProductCode", "Year", "ReporterISO3", "PartnerISO3", "TradeFlowCode"
        )
        if column in identity_columns
    ]
    result = (
        data.groupby(identity_columns, as_index=False, dropna=False)
        .agg(aggregations)
        .sort_values(sort_columns, kind="mergesort")
        .reset_index(drop=True)
    )
    # 保持旧版拆分文件的主要字段，同时保留本次要求汇总的贸易额。
    return result.drop(
        columns=[column for column in ("Nomenclature", "TradeFlowCode") if column in result],
        errors="ignore",
    )


def export_by_product_and_year(df, output_base=OUTPUT_BASE):
    """沿用原有“产品组代码/年份.xlsx”的目录结构写出结果。"""
    output_root = Path(output_base)
    for (product_code, year), year_group in df.groupby(
        ["ProductCode", "Year"], sort=True, dropna=False
    ):
        folder_path = output_root / str(product_code)
        folder_path.mkdir(parents=True, exist_ok=True)
        output_file = folder_path / f"{int(year)}.xlsx"
        print(f"正在写入: {output_file}")
        year_group.to_excel(output_file, index=False)


def print_audit_summary(raw_df, result_df):
    raw_codes = set(_normalize_product_code(raw_df["ProductCode"]).dropna())
    missing_codes = sorted(set(SOURCE_TO_TARGET).difference(raw_codes))
    unknown_codes = sorted(raw_codes.difference(SOURCE_TO_TARGET))
    print(f"原始行数: {len(raw_df):,}")
    print(f"筛选并汇总后行数: {len(result_df):,}")
    print(f"结果产品组数: {result_df['ProductCode'].nunique()}")
    if missing_codes:
        print("警告：输入中未出现的计划六位码: " + ", ".join(missing_codes))
    if unknown_codes:
        preview = ", ".join(unknown_codes[:20])
        suffix = " ..." if len(unknown_codes) > 20 else ""
        print(f"提示：已忽略不在计划内的产品码（前20个）: {preview}{suffix}")
    if not result_df.empty:
        summary = (
            result_df.groupby("ProductCode", as_index=False)
            .agg(记录数=("Quantity", "size"), 贸易量=("Quantity", "sum"))
            .sort_values("ProductCode")
        )
        print("\n各产品组汇总：")
        print(summary.to_string(index=False))


def main(input_file=INPUT_FILE, output_base=OUTPUT_BASE):
    raw_df = load_trade_data(input_file)
    result_df = transform_trade_data(raw_df)
    print_audit_summary(raw_df, result_df)
    export_by_product_and_year(result_df, output_base)
    print("所有数据处理完毕。")


if __name__ == "__main__":
    main()
