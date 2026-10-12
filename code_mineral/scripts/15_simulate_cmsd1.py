# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import pandas as pd
import networkx as nx
import os
import math
from pandas.api.types import CategoricalDtype

# === 路径与数据加载 ===
risk_file     = r'data/raw/policy_scenarios.xlsx'
icrg_file     = r'data/raw/ICRG.xlsx'
distance_file = r'data/raw/country_capital_distances.txt'
# 年度出口量数据文件路径
export_file   = r'data/processed/年度_产业出口量_2000-2023_全国家.xlsx'
base_dir      = r'data/processed'
output_path   = os.path.join(base_dir, '情景1_高风险国家_new_算数平均分母不变.xlsx')

# === 新的选择高风险国家逻辑 ===
# 1. 从2023年年度出口量数据中选出total列前50名国家
df_export2023 = pd.read_excel(export_file, sheet_name='2023')
top50_countries = (
    df_export2023.sort_values(by='total', ascending=False)
    .head(50)['country'].tolist()
)

# 2. 读取地缘政治风险数据
df_risk2022 = pd.read_excel(risk_file, sheet_name='2022')

# 3. 为前50名国家找到对应的地缘政治风险值，然后选出风险最高的前30名
top50_risk = df_risk2022[df_risk2022['ISO3'].isin(top50_countries)].copy()
highriskcountry = (
    top50_risk.sort_values(by='Political Risk Rating')
    .head(30)['ISO3'].tolist()
)

# === 载入 ICRG & 空间距离 网络 ===
ICRG = pd.read_excel(icrg_file, sheet_name="2000-2020ICRG")
edges = []
with open(distance_file, 'r') as f:
    for L in f:
        a,b,d = L.strip().split(',')
        edges.append((a,b,float(d)))
countrydistanceG = nx.DiGraph()
countrydistanceG.add_weighted_edges_from(edges)

# === 矿产列表 & 产业分类 ===
mineralHS_list = [2504,2601,2602,2603,2604,2605,2606,2607,2608,2609,
                  2610,2613,2614,2846,8107,8112,261610,280450,250510,280490,283691]
solar = [8112,280490,261610,280450,2609,8107,2604,250510,2608,2606,2603,2601,2607]
wind  = [2610,2605,2613,2846,2602,2608,2606,2603,2601,2607]
evs   = [2504,283691,2614,2846,2602,2604,250510,2606,2603,2601,2607]

# === 指标计算函数 ===
def compute_metrics(G, orig_in, orig_out, nodes):
    INm, HHI, dist = {}, {}, {}
    for p in nodes:
        tot_in = orig_in[p]
        # IN
        INm[p] = sum(
            (G[j][p]['weight']/tot_in) *
            (1 - (float(ICRG.loc[ICRG.ISO3==j, 2023])/100)
               if j in ICRG.ISO3.values else 1-0.92375)
            for j in G.predecessors(p)
        )
        # HHI
        HHI[p] = sum((G[j][p]['weight']/tot_in)**2 for j in G.predecessors(p))
        # distance
        IR = sum(
            (G[j][p]['weight']/orig_out.get(j,1)) /
            (countrydistanceG[j][p]['weight'] if countrydistanceG.has_edge(j,p) else 10.47889)
            for j in G.predecessors(p)
        )
        dist[p] = 1 - math.log(IR) if IR>0 else 0.0

    return pd.DataFrame({
        'node':     nodes,
        'IN':       [INm[n] for n in nodes],
        'HHI':      [HHI[n] for n in nodes],
        'distance':[dist[n] for n in nodes]
    })

# === ERL 计算函数 ===
def compute_erl(baseline_values, shocked_values):
    IN_old, HHI_old, dist_old = baseline_values
    IN_new, HHI_new, dist_new = shocked_values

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

    return (IN_change + HHI_change + dist_change) / 3

# === 主循环，收集 disruption_rows 和 detail_rows ===
disruption_rows = []
detail_rows     = []
for mineralHS in mineralHS_list:
    fp = os.path.join(base_dir, str(mineralHS), '2023.xlsx')
    if not os.path.exists(fp):
        continue

    df_raw  = pd.read_excel(fp).rename(columns={'Quantity':'weight'})
    df_data = df_raw.drop(columns=['ProductCode','ReporterName','PartnerName','Year','TradeFlowName'], errors='ignore')

    G0 = nx.from_pandas_edgelist(df_data, 'PartnerISO3','ReporterISO3',['weight'], create_using=nx.DiGraph())
    # 清洗：去除 FRE，HKG/MAC 合并到 CHN，自环与零权重
    for iso in ['FRE']:
        if iso in G0: G0.remove_node(iso)
    for old in ['HKG','MAC']:
        if old in G0: G0 = nx.relabel_nodes(G0, {old:'CHN'})
    for u,v,d in list(G0.edges(data=True)):
        if d['weight']==0 or u==v:
            G0.remove_edge(u,v)
    H = nx.DiGraph()
    for u,v,d in G0.edges(data=True):
        w = d['weight'] + (H[u][v]['weight'] if H.has_edge(u,v) else 0)
        H.add_edge(u,v,weight=w)

    orig_in  = dict(H.in_degree(weight='weight'))
    orig_out = dict(H.out_degree(weight='weight'))
    nodes    = [n for n,deg in orig_in.items() if deg>0]
    if not nodes:
        continue

    DF0     = compute_metrics(H, orig_in, orig_out, nodes)
    total_in= sum(orig_in.values())
    importr = {p:orig_in[p]/total_in for p in nodes}

    # 对每个高风险国家做"全断"（percent=1.0）
    for country in highriskcountry:
        if orig_out.get(country,0)==0:
            continue
        G_sim = H.copy()
        G_sim.remove_edges_from(list(H.out_edges(country)))
        DF1 = compute_metrics(G_sim, orig_in, orig_out, nodes)

        # 计算总影响 & 逐目标国家 iv
        impact_sum = 0.0
        cnt_imp    = 0
        for p in nodes:
            o = DF0.loc[DF0.node==p, ['IN','HHI','distance']].iloc[0]
            n = DF1.loc[DF1.node==p, ['IN','HHI','distance']].iloc[0]

            iv = compute_erl(
                baseline_values=(o.IN, o.HHI, o.distance),
                shocked_values=(n.IN, n.HHI, n.distance)
            )

            weighted_iv = importr[p] * iv
            impact_sum += weighted_iv
            if iv>=1e-9:
                cnt_imp += 1
            # 明细行
            detail_rows.append({
                'country':       country,
                'mineral':       mineralHS,
                'percent':       1.0,
                'target_country':p,
                'iv':            iv
            })

        disruption_rows.append({
            'country': country,
            'mineral': mineralHS,
            'percent': 1.0,
            'mineral_impact': impact_sum,
            'total_nodes': len(nodes),
            'n_impacted_countries': cnt_imp
        })

# === 汇总 DataFrame ===
df_disruption = pd.DataFrame(disruption_rows)
df_detail     = pd.DataFrame(detail_rows)

# 按高风险顺序排序
cat = CategoricalDtype(categories=highriskcountry, ordered=True)
df_disruption['country'] = df_disruption['country'].astype(cat)
df_disruption.sort_values(['country','mineral'], inplace=True)

# 将明细表 pivot 成"每列一个 target_country"
wide = df_detail.pivot_table(
    index=['country','mineral','percent'],
    columns='target_country',
    values='iv',
    fill_value=0
).reset_index()

# 合并回 disruption 表
df_final = df_disruption.merge(wide, on=['country','mineral','percent'], how='left')

# === 构建 Industry_Impact 表 ===
industry_rows = []
for _, r in df_final.iterrows():
    hs  = r['mineral']
    mi  = r['mineral_impact']
    industry_rows.append({
        'country': r['country'],
        'mineral': hs,
        'percent': r['percent'],
        'solar':   mi if hs in solar else 0.0,
        'wind':    mi if hs in wind  else 0.0,
        'evs':     mi if hs in evs   else 0.0
    })
df_ind = pd.DataFrame(industry_rows)

# === 导出到 Excel ===
with pd.ExcelWriter(output_path) as writer:
    df_final.to_excel(writer, sheet_name='Disruption_Result', index=False)
    df_ind .to_excel(writer, sheet_name='Industry_Impact',   index=False)

print("情景1结果已导出至：", output_path)
print(f"选出的前30个高风险国家: {highriskcountry}")
print(f"从{len(top50_countries)}个主要出口国中筛选出的高风险国家")
