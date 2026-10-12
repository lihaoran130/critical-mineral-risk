# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import pandas as pd
import os
import networkx as nx

# 定义矿产HS编码列表
mineralHS_list_all = [2504, 2601, 2602, 2603, 2604, 2605, 2606, 2607, 2608, 2609, 2610, 2613, 2614, 2846, 8107, 8112,
                      250510, 261610, 280450, 280490, 283691]

results = []

for hs in mineralHS_list_all:
    for year in range(2000, 2024):
        folder_path = f'data/processed/{hs}/'
        file_path = os.path.join(folder_path, f'{year}.xlsx')

        if not os.path.exists(file_path):
            continue

        try:
            df = pd.read_excel(file_path)
        except Exception as e:
            print(f"读取失败: {file_path}, 错误: {e}")
            continue

        # 确保包含所需列
        # 数据清理
        df = df.rename(columns={'Quantity': 'weight'})
        if not {'ReporterISO3', 'PartnerISO3', 'weight'}.issubset(df.columns):
            continue

        df = df.dropna(subset=['weight'])

        # 构建网络
        H = nx.from_pandas_edgelist(df, source='PartnerISO3', target='ReporterISO3', edge_attr='weight',
                                    create_using=nx.DiGraph())
        if 'FRE' in H.nodes():
            H.remove_node('FRE')
        if 'HKG' in H.nodes():
            H = nx.relabel_nodes(H, {'HKG': 'CHN'})
        if 'MAC' in H.nodes():
            H = nx.relabel_nodes(H, {'MAC': 'CHN'})
        # 去除权重为 0 的边
        for u, v, w in list(H.edges(data=True)):
            if w['weight'] == 0:
                H.remove_edge(u, v)
        # 构建新的整合网络
        G = nx.DiGraph()
        for u, v, data in H.edges(data=True):
            if G.has_edge(u, v):
                G[u][v]['weight'] += data['weight']
            else:
                if data['weight'] != 0:
                    G.add_edge(u, v, weight=data['weight'])

        G.remove_edges_from([(u, v) for u, v in G.edges() if u == v])

        # 计算出口（出边加权和）
        export_weights = dict(G.out_degree(weight='weight'))
        export_total = sum(export_weights.values())
        export_top5 = sorted(export_weights.items(), key=lambda x: x[1], reverse=True)[:5]
        print(G)
        for rank, (country, value) in enumerate(export_top5, 1):
            results.append({
                'year': year,
                'MineralHS': hs,
                'Flow': 'Export',
                'Rank': rank,
                'Country': country,
                'Weight': value,
                'Global_Total': export_total,
                'Share (%)': (value / export_total) * 100 if export_total > 0 else 0
            })
        print(results)
        # 计算进口（入边加权和）
        import_weights = dict(G.in_degree(weight='weight'))
        import_total = sum(import_weights.values())
        import_top5 = sorted(import_weights.items(), key=lambda x: x[1], reverse=True)[:5]

        for rank, (country, value) in enumerate(import_top5, 1):
            results.append({
                'year': year,
                'MineralHS': hs,
                'Flow': 'Import',
                'Rank': rank,
                'Country': country,
                'Weight': value,
                'Global_Total': import_total,
                'Share (%)': (value / import_total) * 100 if import_total > 0 else 0
            })

# 保存结果
result_df = pd.DataFrame(results)
output_path = 'data/processed/关键矿产前五进出口国及占比.xlsx'
result_df.to_excel(output_path, index=False)

print(f"✅ 导出完成：{output_path}")
