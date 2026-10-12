# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import os
import pandas as pd

# === 文件路径设置 ===
input_file = "data/processed/贸易数据总.xlsx"
output_base = "data/processed/"

# === 读取Excel数据 ===
df = pd.read_excel(input_file)

# === 删除不需要的列 ===
cols_to_drop = ["Nomenclature", "TradeFlowCode", "TradeValue in 1000 USD"]
df = df.drop(columns=[col for col in cols_to_drop if col in df.columns])

# === 删除Quantity为空的行 ===
df = df[df["Quantity"].notna()]

# === 保留Year在2000到2023之间的数据 ===
df = df[(df["Year"] >= 2000) & (df["Year"] <= 2023)]

# === 删除PartnerISO3或ReporterISO3中包含指定值的行 ===
exclude_iso3 = ["allcountry", "ATF", "FRE", "PSE", "OAS", "UNS", "EUN"]
df = df[~df["PartnerISO3"].isin(exclude_iso3)]
df = df[~df["ReporterISO3"].isin(exclude_iso3)]

# === 按照ProductCode分组并处理每个分组 ===
product_groups = df.groupby("ProductCode")

for product_code, product_group in product_groups:
    folder_path = os.path.join(output_base, str(product_code))
    os.makedirs(folder_path, exist_ok=True)  # 创建矿产子文件夹

    # 按照Year进行分组，每年生成一个Excel文件
    year_groups = product_group.groupby("Year")
    for year, year_group in year_groups:
        output_file = os.path.join(folder_path, f"{year}.xlsx")
        print(f"正在写入: {output_file}")
        year_group.to_excel(output_file, index=False)

print("✅ 所有数据处理完毕。")
