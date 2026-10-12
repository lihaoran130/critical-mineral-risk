# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import os
import pandas as pd
from collections import defaultdict

# -----------------------------
# 参数设置
# -----------------------------
folder_path = 'data/processed/国家风险汇总标准化/'
years = [str(y) for y in range(2000, 2024)]

# 各产业矿种列表
solar_hs = [8112, 280490, 261610, 280450, 2609, 8107, 2604, 250510, 2608, 2606, 2603, 2601, 2607]
wind_hs  = [2610, 2605, 2613, 2846, 2602, 2608, 2606, 2603, 2601, 2607]
evs_hs   = [2504, 283691, 2614, 2846, 2602, 2604, 250510, 2606, 2603, 2601, 2607]

industry_map = {
    'solar': solar_hs,
    'wind': wind_hs,
    'evs': evs_hs
}

# -----------------------------
# 主处理流程
# -----------------------------
for industry_name, hs_list in industry_map.items():
    num_minerals = len(hs_list)
    hs_year_node_risk = {hs: {year: {} for year in years} for hs in hs_list}
    all_nodes = set()

    for file_name in os.listdir(folder_path):
        if not file_name.endswith('.xlsx'):
            continue

        try:
            hs_code = int(file_name.split('_')[1])
        except:
            continue

        if hs_code not in hs_list:
            continue

        file_path = os.path.join(folder_path, file_name)

        for year in years:
            try:
                df = pd.read_excel(file_path, sheet_name=year)
            except:
                continue

            if not {'node', 'IN', 'HHI','distance','com_outer','competition','Bilateral_pattern'}.issubset(df.columns):
                continue

            df['sum'] = (df['IN'] + df['HHI'] + df['distance'] + df['com_outer'] + df['competition'] + df['Bilateral_pattern']) / 6

            for _, row in df.iterrows():
                node = row['node']
                value = row['sum']
                hs_year_node_risk[hs_code][year][node] = value
                all_nodes.add(node)

    # -----------------------------
    # 构建 node-year 平均风险表
    # -----------------------------
    node_year_avg_risk = defaultdict(lambda: {year: 0 for year in years})

    for node in all_nodes:
        for year in years:
            total = 0
            for hs in hs_list:
                total += hs_year_node_risk[hs][year].get(node, 0)
            avg = total / num_minerals
            node_year_avg_risk[node][year] = round(avg, 3)

    # -----------------------------
    # 输出为 Excel
    # -----------------------------
    df_output = pd.DataFrame.from_dict(node_year_avg_risk, orient='index')
    df_output = df_output[years]
    output_path = f'data/processed/{industry_name}_国家风险.xlsx'
    df_output.to_excel(output_path)

    print(f"✅ {industry_name} 已完成并保存：{output_path}")
