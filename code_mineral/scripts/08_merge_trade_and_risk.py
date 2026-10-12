# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import pandas as pd

# 读取矿产风险汇总数据
risk_data = pd.read_csv(
    'data/processed/矿产风险汇总-合并标准化.csv'
)

# 读取贸易量、节点、边数数据
trade_data = pd.read_excel(
    'data/processed/网络指标_2000-2023.xlsx'
)

# 读取HS码与矿产名称映射表
hs_mapping = pd.read_excel(
    'data/processed/HS码和矿产.xlsx'
)[['MineralHS', 'Mineral']]

# 确保列类型一致
risk_data['year'] = risk_data['year'].astype(int)
trade_data['MineralHS'] = trade_data['MineralHS'].astype(int)
hs_mapping['MineralHS'] = hs_mapping['MineralHS'].astype(int)

# 合并风险数据与网络指标
merged_data = pd.merge(risk_data, trade_data, on=['year', 'MineralHS'], how='inner')

# 添加 RISKnew 列为 (MC + MV) / 2
merged_data['RISKnew'] = (merged_data['MC'] + merged_data['MV']) / 2

# 添加 Mineral 列（HS码对应矿产名）
merged_data = pd.merge(merged_data, hs_mapping, on='MineralHS', how='left')

# 保存合并结果
output_path = 'data/processed/贸易量风险合并结果-合并标准化.xlsx'
merged_data.to_excel(output_path, index=False)

print(f"✅ 合并完成，已添加 RISKnew 和 Mineral 列，结果保存至：{output_path}")
