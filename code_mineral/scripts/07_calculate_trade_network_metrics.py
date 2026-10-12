# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import os
import pandas as pd
import networkx as nx
import powerlaw  # 需要安装 powerlaw 库：pip install powerlaw

# 定义矿产HS编码列表
mineralHS_list_all = [2504, 2601, 2602, 2603, 2604, 2605, 2606, 2607, 2608, 2609, 2610, 2613, 2614, 2846, 8107, 8112,
                      250510, 261610, 280450, 280490, 283691]

# 初始化DataFrame
trade_data_list = []  # 使用列表提高效率

# 遍历每个矿产HS编码文件夹，处理2000年到2022年的数据
for mineralHS in mineralHS_list_all:
    for year in range(2000, 2024):
        folder_path = f'data/processed/{mineralHS}/'
        file_path = os.path.join(folder_path, f'{year}.xlsx')

        if not os.path.exists(file_path):
            continue

        # 读取Excel文件
        df = pd.read_excel(file_path)

        # 数据清理
        df = df.rename(columns={'Quantity': 'weight'})
        data = df.drop(columns=["ProductCode", "ReporterName", "PartnerName", "TradeFlowName"], errors='ignore')

        # 计算总进口量
        total_import = data['weight'].sum()

        # 建立网络图
        network = nx.from_pandas_edgelist(data, 'PartnerISO3', 'ReporterISO3', ['weight'], create_using=nx.DiGraph())
        if 'FRE' in network.nodes():
            network.remove_node('FRE')
        if 'HKG' in network.nodes():
            network = nx.relabel_nodes(network, {'HKG': 'CHN'})
        if 'MAC' in network.nodes():
            network = nx.relabel_nodes(network, {'MAC': 'CHN'})
        # 去除权重为0的边
        for u, v, w in list(network.edges(data=True)):
            if w['weight'] == 0:
                network.remove_edge(u, v)

        # 整合网络（合并重复边）
        H = nx.DiGraph()
        for u, v, d in network.edges(data=True):
            if H.has_edge(u, v):
                H[u][v]['weight'] += d['weight']
            else:
                if d['weight'] != 0:
                    H.add_edge(u, v, weight=d['weight'])

        # 去除自循环
        H.remove_edges_from([(u, v) for u, v in H.edges() if u == v])

        # 计算每个国家的进口量和出口量
        country_imports = dict(H.in_degree(weight='weight'))
        country_exports = dict(H.out_degree(weight='weight'))

        # 统计进口量 > 出口量 的国家数量
        import_gt_export = sum(1 for node in H.nodes() if country_imports.get(node, 0) > country_exports.get(node, 0))

        # 统计出口量 > 进口量 的国家数量
        export_gt_import = sum(1 for node in H.nodes() if country_exports.get(node, 0) > country_imports.get(node, 0))


        # 计算节点和边
        num_nodes = len(H.nodes())
        edge_count = len(H.edges())

        non_zero_in_degree_nodes = [node for node in H.nodes() if H.in_degree(node, weight='weight') != 0]
        non_zero_out_degree_nodes = [node for node in H.nodes() if H.out_degree(node, weight='weight') != 0]


        # 计算平均度
        avg_degree = sum(dict(H.degree()).values()) / num_nodes if num_nodes > 0 else 0
        # 计算平均入度
        avg_indegree = sum(dict(H.in_degree()).values()) / len(non_zero_in_degree_nodes) if len(non_zero_in_degree_nodes) > 0 else 0
        # 计算平均出度
        avg_outdegree = sum(dict(H.out_degree()).values()) / len(non_zero_out_degree_nodes) if len(non_zero_out_degree_nodes) > 0 else 0
        # 计算入度/出度
        avg_inout = avg_indegree / avg_outdegree

        # StronglyConnected: 是否为强连通图（True/False）。
        # WeaklyConnected: 是否为弱连通图（True/False）。
        # NumSCCs: 强连通分量数量。
        # LargestSCCSize: 最大强连通分量的大小。
        # AvgSCCSize: 平均强连通分量大小。
        # 计算网络连通性指标
        strongly_connected = nx.is_strongly_connected(H)
        weakly_connected = nx.is_weakly_connected(H)
        num_sccs = nx.number_strongly_connected_components(H)
        largest_scc_size = max(len(c) for c in nx.strongly_connected_components(H))
        avg_scc_size = sum(len(c) for c in nx.strongly_connected_components(H)) / num_sccs if num_sccs > 0 else 0

        # 计算平均路径长度
        if strongly_connected:
            avg_path_length = nx.average_shortest_path_length(H)
        else:
            sccs = list(nx.strongly_connected_components(H))
            total_nodes = len(H.nodes())
            path_length_sum = 0
            for scc in sccs:
                subgraph = H.subgraph(scc)
                if len(subgraph) > 1:
                    path_length_sum += len(subgraph) * nx.average_shortest_path_length(subgraph)
            avg_path_length = path_length_sum / total_nodes if total_nodes > 0 else None

        # **转换为无向图计算聚类系数和模块度**
        H_undirected = H.to_undirected()

        # 计算聚类系数
        clustering_coeff = nx.average_clustering(H_undirected) if num_nodes > 1 else 0

        # 计算密度
        density = nx.density(H)

        # 计算模块度
        try:
            from networkx.algorithms import community

            communities = community.greedy_modularity_communities(H_undirected)
            modularity = community.modularity(H_undirected, communities)
        except:
            modularity = None  # 计算失败则赋值 None

        # **计算度分布拟合的幂指数**
        try:
            # 获取所有出度
            out_degrees = [d for _, d in H.out_degree()]
            in_degrees = [d for _, d in H.in_degree()]

            # 只考虑度大于0的点
            out_degrees = [d for d in out_degrees if d > 0]
            in_degrees = [d for d in in_degrees if d > 0]

            # 拟合幂律指数
            if len(out_degrees) > 1:
                fit_out = powerlaw.Fit(out_degrees)
                out_degree_exp = fit_out.alpha
            else:
                out_degree_exp = None  # 若度数太少，则设为 None

            if len(in_degrees) > 1:
                fit_in = powerlaw.Fit(in_degrees)
                in_degree_exp = fit_in.alpha
            else:
                in_degree_exp = None

        except:
            out_degree_exp = None
            in_degree_exp = None

        # 汇总数据
        summary_data = {
            'year': year,
            'MineralHS': mineralHS,
            'Import': total_import,
            'Nodes': num_nodes,
            'Edges': edge_count,
            'AvgDegree': avg_degree,
            'AvginDegree': avg_indegree,
            'AvgoutDegree': avg_outdegree,
            'Avginout': avg_inout,
            'AvgPathLength': avg_path_length,
            'ClusteringCoeff': clustering_coeff,
            'Modularity': modularity,
            'Density': density,
            'StronglyConnected': strongly_connected,
            'WeaklyConnected': weakly_connected,
            'NumSCCs': num_sccs,
            'LargestSCCSize': largest_scc_size,
            'AvgSCCSize': avg_scc_size,
            'OutDegreeExp': out_degree_exp,  # 出度幂指数
            'InDegreeExp': in_degree_exp , # 入度幂指数
            'ImportGTExport': import_gt_export,
            'ExportGTImport': export_gt_import

        }

        trade_data_list.append(summary_data)

# 生成最终 DataFrame
trade_data = pd.DataFrame(trade_data_list)

# 保存结果
output_path = 'data/processed/网络指标_2000-2023.xlsx'
trade_data.to_excel(output_path, index=False)

print("所有年份的进出口数据处理完成，结果已保存到 '网络指标_2000-2023.xlsx'.")
