# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import pandas as pd
import networkx as nx
import os
import numpy as np
import math
import random

# === 矿产列表：出口份额 > 10% 的国家将被模拟中断 ===
mineralHS_list = [
    2504, 2601, 2602, 2603, 2604, 2605, 2606, 2607,
    2608, 2609, 2610, 2613, 2614, 2846, 8107,
    8112, 261610, 280450, 250510, 280490, 283691
]
#
# === 产业链分类，用于判断矿产所属产业 ===
solar = [8112, 280490, 261610, 280450, 2609, 8107, 2604, 250510, 2608, 2606, 2603, 2601, 2607]
wind  = [2610, 2605, 2613, 2846, 2602, 2608, 2606, 2603, 2601, 2607]
evs   = [2504, 283691, 2614, 2846, 2602, 2604, 250510, 2606, 2603, 2601, 2607]

# === 读取空间距离 ===
countryedges = []
with open(r"data/raw/country_capital_distances.txt") as f:
    for line in f:
        a, b, d = line.strip().split(",")
        countryedges.append((a, b, float(d)))
countrydistanceG = nx.DiGraph()
countrydistanceG.add_weighted_edges_from(countryedges)

# === 读取政治风险数据 ===
ICRG = pd.read_excel(
    r'data/raw/ICRG.xlsx',
    sheet_name="2000-2020ICRG"
)

# 用于收集所有可能的节点（国家），以便构建完整列
all_nodes_set = set()

# 用于存放每个矿产、每个高出口国、每个断点比例的结果行
df_per_rows = []

# === 计算 IN、HHI、distance 函数 ===
def compute_metrics(G, orig_in, orig_out, nodes):
    INm, HHI, dist = {}, {}, {}
    for p in nodes:
        total_in = orig_in[p]
        # 计算 IN（加权 ICRG 风险调节）
        IN_val = 0.0
        for j in G.predecessors(p):
            w_jp = G[j][p]['weight']
            if j in ICRG.ISO3.values:
                icrg_val = float(ICRG.loc[ICRG.ISO3 == j, 2023])
            else:
                icrg_val = 0.92375 * 100
            IN_val += (w_jp / total_in) * (1 - (icrg_val / 100))
        INm[p] = IN_val

        # 计算 HHI
        HHI[p] = sum((G[j][p]['weight'] / total_in) ** 2 for j in G.predecessors(p))

        # 计算 distance（基于 IR）
        IR = 0.0
        for j in G.predecessors(p):
            w_jp = G[j][p]['weight']
            denom = orig_out.get(j, 1)
            if countrydistanceG.has_edge(j, p):
                dist_w = countrydistanceG[j][p]['weight']
            else:
                dist_w = 10.47889
            IR += (w_jp / denom) / dist_w
        dist[p] = 1 - math.log(IR) if IR > 0 else 0.0

    return pd.DataFrame({
        'node':     nodes,
        'IN':       [INm[n] for n in nodes],
        'HHI':      [HHI[n] for n in nodes],
        'distance': [dist[n] for n in nodes]
    })

# === 设置每个高出口国的随机模拟次数 ===
num_simulations = 1000
# === 断点比例列表：从 0.1 到 0.9 ===
fractions = [i / 10 for i in range(1, 10)]

# === 遍历每个矿产 ===
for mineralHS in mineralHS_list:
    path = os.path.join(
        r'data/processed/',
        str(mineralHS),
        '2023.xlsx'
    )
    if not os.path.exists(path):
        continue

    df_raw = pd.read_excel(path).rename(columns={'Quantity': 'weight'})
    df_data = df_raw.drop(
        columns=['ProductCode', 'ReporterName', 'PartnerName', 'Year', 'TradeFlowName'],
        errors='ignore'
    )

    # 构建初始图 G0
    G0 = nx.from_pandas_edgelist(
        df_data, 'PartnerISO3', 'ReporterISO3', ['weight'], create_using=nx.DiGraph()
    )
    if 'FRE' in G0:
        G0.remove_node('FRE')
    if 'HKG' in G0:
        G0 = nx.relabel_nodes(G0, {'HKG': 'CHN'})
    if 'MAC' in G0:
        G0 = nx.relabel_nodes(G0, {'MAC': 'CHN'})
    # 去除权重为 0 的边
    for u, v, w in list(G0.edges(data=True)):
        if w['weight'] == 0:
            G0.remove_edge(u, v)
    # 合并边并去除自环
    H = nx.DiGraph()
    for u, v, d in G0.edges(data=True):
        if u == v:
            continue
        w = d['weight']
        if H.has_edge(u, v):
            w += H[u][v]['weight']
        H.add_edge(u, v, weight=w)
    print(H)
    orig_in = dict(H.in_degree(weight='weight'))
    orig_out = dict(H.out_degree(weight='weight'))
    nodes = [n for n, deg in orig_in.items() if deg > 0]
    if not nodes:
        continue

    # 计算中断前的各节点指标
    DF0 = compute_metrics(H, orig_in, orig_out, nodes)

    # 总进口权重与占比
    inweight = sum(orig_in.values())
    importr = {p: orig_in[p] / inweight for p in nodes}

    # 筛选出口 > 10% 的高出口国
    total_exports = sum(orig_out.values())
    if total_exports == 0:
        continue
    high_countries = [c for c, tot in orig_out.items() if tot / total_exports > 0.10]
    if not high_countries:
        continue

    # 对每个高出口国进行不同断点比例的随机中断仿真
    for country in high_countries:
        outgoing_edges = list(H.out_edges(country))
        if not outgoing_edges:
            continue

        for frac in fractions:
            sim_rows = []  # 存放每次模拟的结果
            k_remove = max(1, int(len(outgoing_edges) * frac))

            for _ in range(num_simulations):
                # 每次模拟都拷贝原图
                G_sim = H.copy()
                # 随机选取 k_remove 条边进行中断
                to_remove = random.sample(outgoing_edges, k_remove)
                G_sim.remove_edges_from(to_remove)

                # 重新计算各节点指标
                DF1 = compute_metrics(G_sim, orig_in, orig_out, nodes)

                # 逐节点计算 countryimpact
                countryimpact = {}
                impacted = 0
                for p in nodes:
                    row0 = DF0.loc[DF0.node == p, ['IN', 'HHI', 'distance']].iloc[0]
                    row1 = DF1.loc[DF1.node == p, ['IN', 'HHI', 'distance']].iloc[0]
                    IN_old    = row0['IN']
                    HHI_old   = row0['HHI']
                    dist_old  = row0['distance']
                    IN_new    = row1['IN']
                    HHI_new   = row1['HHI']
                    dist_new  = row1['distance']

                    # 分别计算三个指标的相对变化，再取算术平均
                    IN_change = (
                        abs(IN_old - IN_new) / IN_old
                        if IN_old != 0
                        else (0.0 if IN_new == 0 else 1.0)
                    )

                    HHI_change = (
                        abs(HHI_old - HHI_new) / HHI_old
                        if HHI_old != 0
                        else (0.0 if HHI_new == 0 else 1.0)
                    )

                    dist_change = (
                        abs(dist_old - dist_new) / dist_old
                        if dist_old != 0
                        else (0.0 if dist_new == 0 else 1.0)
                    )

                    impact_val = (IN_change + HHI_change + dist_change) / 3

                    countryimpact[p] = impact_val
                    # 如果影响值大于等于阈值 1e-9，则认为该国家受影响
                    if impact_val >= 1e-9:
                        impacted += 1

                # 计算该次模拟的 mineralimpact
                mineralimpact = sum(importr[p] * countryimpact[p] for p in nodes)

                # 组织该次模拟的输出行
                row = {
                    'country':              country,
                    'mineral':              mineralHS,
                    'percent':              frac,
                    'mineral_impact':       mineralimpact,
                    'total_nodes':          H.number_of_nodes(),
                    'n_impacted_countries': impacted
                }
                # 将每个节点的 countryimpact 加入 row，并更新 all_nodes_set
                for p in nodes:
                    row[p] = countryimpact[p]
                    all_nodes_set.add(p)

                sim_rows.append(row)

            # 将 1000 次模拟的结果取平均
            df_sim = pd.DataFrame(sim_rows)
            num_cols = [
                c for c in df_sim.columns
                if c not in ['country', 'mineral', 'percent', 'mineral_impact', 'total_nodes', 'n_impacted_countries']
            ]
            df_sim[num_cols] = df_sim[num_cols].where(df_sim[num_cols].notna(), 0)

            mean_row = df_sim.mean(numeric_only=True).to_dict()
            mean_row.update({
                'country':              country,
                'mineral':              mineralHS,
                'percent':              frac,
                'mineral_impact':       mean_row.get('mineral_impact', 0.0),
                'total_nodes':          H.number_of_nodes(),
                # 平均受影响国家数
                'n_impacted_countries': mean_row.get('n_impacted_countries', 0.0)
            })
            # 重新补齐节点列值
            for p in nodes:
                if p not in mean_row:
                    mean_row[p] = 0.0

            df_per_rows.append(mean_row)
        print("mineralHS and counntry is ",mineralHS,country)

# === 构建 Disruption_Result 表 ===
df_final = pd.DataFrame(df_per_rows).fillna(0)
all_country_list = sorted(all_nodes_set)
columns_order = (
    ['country', 'mineral', 'percent', 'mineral_impact', 'total_nodes', 'n_impacted_countries']
    + all_country_list
)
df_final = df_final.reindex(columns=columns_order).fillna(0)

# === 构建 Industry_Impact 表 ===
# 在 solar、wind、evs 列中分别标出该 mineral 所在产业的 mineral_impact
industry_rows = []
for _, row in df_final.iterrows():
    mineralHS = row['mineral']
    country   = row['country']
    frac      = row['percent']
    mi        = row['mineral_impact']
    # 初始化为 0
    solar_val, wind_val, evs_val = 0.0, 0.0, 0.0
    if mineralHS in solar:
        solar_val = mi
    elif mineralHS in wind:
        wind_val = mi
    elif mineralHS in evs:
        evs_val = mi

    industry_rows.append({
        'mineral':       mineralHS,
        'country':       country,
        'percent':       frac,
        'solar':         solar_val,
        'wind':          wind_val,
        'evs':           evs_val
    })

industry_df = pd.DataFrame(industry_rows)

# === 导出结果 ===
output_path = (
    'data/processed/'
    '情景3_随机中断4算数平均.xlsx'
)
with pd.ExcelWriter(output_path) as writer:
    df_final.to_excel(writer, sheet_name='Disruption_Result', index=False)
    industry_df.to_excel(writer, sheet_name='Industry_Impact', index=False)

print("\n所有模拟完成，结果已导出至：", output_path)
