import os
import pandas as pd
import networkx as nx
from collections import defaultdict

# --- 基础路径 ---
base_path = "data/processed"

# --- 矿产 HS 列表 ---
mineralHS_list = [
    2504, 2601, 2602, 2603, 2604, 2605, 2606, 2607, 2608, 2609,
    2610, 2613, 2614, 2846, 8107, 8112, 261610, 280450, 250510, 280490, 283691
]

# --- 年度范围 ---
years = list(range(2000, 2024))

# --- 产业对应 HS 矿产 ---
industry_lists = {
    'solar': [8112, 280490, 261610, 280450, 2609, 8107,
              2604, 250510, 2608, 2606, 2603, 2601, 2607],
    'wind':  [2610, 2605, 2613, 2846, 2602, 2608,
              2606, 2603, 2601, 2607],
    'evs':   [2504, 283691, 2614, 2846, 2602, 2604,2605,
              250510, 2606, 2603, 2601, 2607]
}

# --- 动态存储：country_data[country][industry][year] + total_imports[country][year] ---
country_data = defaultdict(
    lambda: {ind: {yr: 0.0 for yr in years} for ind in industry_lists}
)
total_imports = defaultdict(
    lambda: {yr: 0.0 for yr in years}
)

# --- 遍历所有矿产 & 年份 ---
for hs_code in mineralHS_list:
    for year in years:
        path = os.path.join(base_path, str(hs_code), f"{year}.xlsx")
        if not os.path.exists(path):
            continue

        df = pd.read_excel(path).rename(columns={'Quantity': 'weight'})
        df = df[['PartnerISO3', 'ReporterISO3', 'weight']]

        G = nx.from_pandas_edgelist(
            df, 'PartnerISO3', 'ReporterISO3', ['weight'],
            create_using=nx.DiGraph()
        )
        # 合并 HKG/MAC 到 CHN，移除 FRE
        if 'FRE' in G: G.remove_node('FRE')
        if 'HKG' in G: G = nx.relabel_nodes(G, {'HKG': 'CHN'})
        if 'MAC' in G: G = nx.relabel_nodes(G, {'MAC': 'CHN'})
        # 去除 weight 为 0 的边
        G.remove_edges_from(
            [(u, v) for u, v, d in G.edges(data=True) if d.get('weight', 0) == 0]
        )

        # 计算所有出现节点的进口量（in_edges）
        imports = {
            node: sum(d['weight'] for _, _, d in G.in_edges(node, data=True))
            for node in G.nodes()
        }

        # 累加到 total_imports（所有矿产）
        for country, imp in imports.items():
            total_imports[country][year] += imp

        # 按产业累加
        for industry, hs_list in industry_lists.items():
            if hs_code not in hs_list:
                continue
            for country, imp in imports.items():
                country_data[country][industry][year] += imp

# --- 写入 Excel：每年一个 sheet，并附加 total 列 ---
output = os.path.join(base_path, "年度_产业进口量_2000-2023_全国家.xlsx")
with pd.ExcelWriter(output) as writer:
    for year in years:
        rows = []
        for country in sorted(country_data):
            row = {'country': country}
            # 写入三大产业
            for ind in industry_lists:
                row[ind] = country_data[country][ind][year]
            # 写入所有矿产的总和
            row['total'] = total_imports[country][year]
            rows.append(row)
        pd.DataFrame(rows).to_excel(writer, sheet_name=f"{year}", index=False)

print(f"✅ 完成，文件已保存：{output}")
