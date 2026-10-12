# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import pandas as pd

# 1. 读取数据
risk_data = pd.read_excel(
    'data/processed/贸易量风险合并结果-合并标准化.xlsx',
    sheet_name="Sheet1"
)

# 2. 定义产业矿种对应 HS 列表
solar_hs = [8112, 280490, 261610, 280450, 2609, 8107, 2604, 250510, 2608, 2606, 2603, 2601, 2607]
wind_hs = [2610, 2605, 2613, 2846, 2602, 2608, 2606, 2603, 2601, 2607]
evs_hs = [2504, 283691, 2614, 2846, 2602, 2604, 250510, 2606, 2603, 2601, 2607]

# 3. 获取年份列表
years = sorted(risk_data['year'].unique())

# 4. 矿产名称顺序
mineral_order = ["Al", "Cu", "Fe", "Pb", "RE", "Mn", "Ni", "Si", "Zn", "Cr",
                 "Co", "Ga+", "Gr", "Li", "Mo", "Cd", "Se", "Ag", "Te", "Sn", "Ti"]

# 5. 初始化 summary 表格
summary_results = []

# 6. 写入所有数据到一个 Excel 文件
output_path = "data/processed/2000-2023_矿产和产业.xlsx"

with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
    for year in years:
        risk_year = risk_data[risk_data['year'] == year].copy()

        # 各产业当年平均风险
        def calc(hs_list):
            matched = risk_year[risk_year['MineralHS'].isin(hs_list)]
            return matched['RISKnew'].sum(), matched['RISKnew'].mean()

        solar_sum, solar_mean = calc(solar_hs)
        wind_sum, wind_mean = calc(wind_hs)
        evs_sum, evs_mean = calc(evs_hs)

        # 添加到 summary 列表
        summary_results.append({
            'year': year,
            'solar_sum': solar_sum,
            'solar_mean': solar_mean,
            'wind_sum': wind_sum,
            'wind_mean': wind_mean,
            'evs_sum': evs_sum,
            'evs_mean': evs_mean
        })

        # 差值计算
        diff_rows = []
        for mineral in mineral_order:
            row = {'Mineral': mineral}
            row_data = risk_year[risk_year['Mineral'] == mineral]
            if not row_data.empty:
                hs_code = row_data['MineralHS'].values[0]
                risk_val = row_data['RISKnew'].values[0]

                row['solar_diff'] = risk_val - solar_mean if hs_code in solar_hs else None
                row['wind_diff'] = risk_val - wind_mean if hs_code in wind_hs else None
                row['evs_diff'] = risk_val - evs_mean if hs_code in evs_hs else None
            else:
                row['solar_diff'] = row['wind_diff'] = row['evs_diff'] = None
            diff_rows.append(row)

        # 每年结果写入 sheet
        diff_df = pd.DataFrame(diff_rows)
        diff_df.to_excel(writer, sheet_name=str(year), index=False)

    # 写入 summary sheet
    summary_df = pd.DataFrame(summary_results)
    summary_df.to_excel(writer, sheet_name="summary", index=False)
