"""合并WITS分批下载的ZIP文件，并输出供1EXCEL拆分.py使用的CSV。"""

from io import BytesIO
from pathlib import Path
import zipfile

import pandas as pd


SOURCE_FOLDER = Path("data/raw/wits")
OUTPUT_FILE = Path("data/processed/贸易数据总.csv")

EXPECTED_CODES = {
    "250410", "250490", "250510", "260111", "260112", "260120",
    "260200", "260300", "260400", "260500", "260600", "260700",
    "260800", "260900", "261000", "261310", "261390", "261400",
    "261610", "280450", "280490", "283691", "284610", "284690",
    "810710", "810790", "811230", "811291", "811299",
}
REQUIRED_COLUMNS = {
    "Nomenclature", "ReporterISO3", "ProductCode", "ReporterName",
    "PartnerISO3", "PartnerName", "Year", "TradeFlowName",
    "TradeFlowCode", "TradeValue in 1000 USD", "Quantity",
}
TRADE_KEY = [
    "Nomenclature", "ReporterISO3", "ProductCode", "PartnerISO3",
    "Year", "TradeFlowName",
]


def _read_csv_bytes(content):
    for encoding in ("utf-8-sig", "latin1"):
        try:
            return pd.read_csv(
                BytesIO(content),
                encoding=encoding,
                dtype={"ProductCode": str},
                low_memory=False,
            )
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("unknown", b"", 0, 1, "无法识别WITS CSV编码")


def merge_zip_archives(source_folder, expected_codes=EXPECTED_CODES):
    """读取目录内全部ZIP中的CSV，验证后返回合并数据。"""
    root = Path(source_folder)
    zip_paths = sorted(root.glob("*.zip"))
    if not zip_paths:
        raise FileNotFoundError(f"没有找到ZIP文件: {root}")

    frames = []
    for zip_path in zip_paths:
        with zipfile.ZipFile(zip_path) as archive:
            csv_entries = [
                name for name in archive.namelist() if name.lower().endswith(".csv")
            ]
            if not csv_entries:
                raise ValueError(f"{zip_path.name}中没有CSV文件")
            for entry in csv_entries:
                frame = _read_csv_bytes(archive.read(entry))
                missing = sorted(REQUIRED_COLUMNS.difference(frame.columns))
                if missing:
                    raise ValueError(
                        f"{zip_path.name}/{entry}缺少字段: {', '.join(missing)}"
                    )
                frame["ProductCode"] = (
                    frame["ProductCode"].astype("string").str.strip()
                    .str.replace(r"\.0$", "", regex=True).str.zfill(6)
                )
                frames.append(frame)
                print(f"读取 {zip_path.name}: {len(frame):,} 行")

    merged = pd.concat(frames, ignore_index=True)
    if set(merged["Nomenclature"].dropna().astype(str).str.strip()) != {"H1"}:
        raise ValueError("数据并非全部为HS1996（H1）")
    if set(merged["TradeFlowName"].dropna().astype(str).str.strip()) != {"Import"}:
        raise ValueError("数据并非全部为Import")

    actual_codes = set(merged["ProductCode"].dropna())
    missing_codes = sorted(set(expected_codes).difference(actual_codes))
    unexpected_codes = sorted(actual_codes.difference(expected_codes))
    if missing_codes or unexpected_codes:
        raise ValueError(
            f"产品代码不一致；缺少={missing_codes}，计划外={unexpected_codes}"
        )

    duplicate_count = int(merged.duplicated(TRADE_KEY).sum())
    if duplicate_count:
        raise ValueError(f"发现{duplicate_count:,}条重复贸易键记录，请检查下载范围是否重叠")

    merged["Year"] = pd.to_numeric(merged["Year"], errors="raise").astype(int)
    merged = merged.sort_values(
        ["Year", "ProductCode", "ReporterISO3", "PartnerISO3"],
        kind="mergesort",
    ).reset_index(drop=True)
    return merged


def main():
    merged = merge_zip_archives(SOURCE_FOLDER)
    temp_file = OUTPUT_FILE.with_suffix(".tmp.csv")
    merged.to_csv(temp_file, index=False, encoding="utf-8-sig")
    temp_file.replace(OUTPUT_FILE)
    print(f"合并完成：{len(merged):,}行，保存至：{OUTPUT_FILE}")
    print(f"年份：{merged['Year'].min()}—{merged['Year'].max()}")
    print(f"HS代码数：{merged['ProductCode'].nunique()}")


if __name__ == "__main__":
    main()
