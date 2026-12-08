import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

# 设置NC风格字体
plt.rcParams['font.family'] = 'Arial'
plt.rcParams['font.sans-serif'] = [
    'Arial',
    'Helvetica',
    'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['pdf.fonttype'] = 42
plt.rcParams['ps.fonttype'] = 42
plt.rcParams['svg.fonttype'] = 'none'

# 文件路径
risk_data_file = (
    'data/processed/贸易量风险合并结果-合并标准化.xlsx'
)
classification_data_file = (
    'data/processed/关键矿产前五进出口国及占比.xlsx'
)
CLASSIFICATION_YEARS = list(range(2019, 2024))

# 读取数据
risk_data = pd.read_excel(
    risk_data_file,
    sheet_name='Sheet1'
)

# 清理列名空白
risk_data.columns = risk_data.columns.str.strip()

# 矿产名映射
hs2name = (
    risk_data
    .drop_duplicates(subset=['MineralHS'])
    [['MineralHS', 'Mineral']]
    .set_index('MineralHS')['Mineral']
    .to_dict()
)

# 提取2023年每种矿产的风险
risk_2023 = (
    risk_data[
        risk_data['year'] == 2023
    ]
    .groupby('MineralHS', as_index=False)
    .agg(
        RISKnew=('RISKnew', 'mean'),
        Mineral=('Mineral', 'first')
    )
)

# 按论文图1规则，根据2019—2023年前五大进出口国累计份额均值分类
classification_source = pd.read_excel(
    classification_data_file,
    sheet_name='Sheet1'
)
annual_concentration = (
    classification_source[
        classification_source['year'].isin(CLASSIFICATION_YEARS)
    ]
    .groupby(['year', 'MineralHS', 'Flow'], as_index=False)['Share (%)']
    .sum()
)
five_year_concentration = (
    annual_concentration
    .groupby(['MineralHS', 'Flow'], as_index=False)['Share (%)']
    .mean()
    .pivot(index='MineralHS', columns='Flow', values='Share (%)')
)


def classify_trade_structure(row):
    if row['Export'] > 80 and row['Import'] > 80:
        return 'Group 2'
    if row['Export'] > row['Import'] and row['Import'] < 80:
        return 'Group 1'
    if row['Import'] > row['Export'] and row['Export'] < 80:
        return 'Group 3'
    raise ValueError(
        f"无法分类：Export={row['Export']}, Import={row['Import']}"
    )


five_year_concentration['Group'] = five_year_concentration.apply(
    classify_trade_structure,
    axis=1
)
classification_map = five_year_concentration['Group'].to_dict()
target_order = sorted(classification_map)
group1 = {
    hs for hs, group in classification_map.items() if group == 'Group 1'
}
group2 = {
    hs for hs, group in classification_map.items() if group == 'Group 2'
}
group3 = {
    hs for hs, group in classification_map.items() if group == 'Group 3'
}


def assign_group(hs):
    return classification_map.get(hs)


# 数据整理
risk_merged = risk_2023[
    risk_2023['MineralHS'].isin(target_order)
].copy()

risk_merged['Group'] = (
    risk_merged['MineralHS']
    .map(assign_group)
)

group_order = {
    'Group 1': 1,
    'Group 2': 2,
    'Group 3': 3
}

risk_merged['_group_order'] = (
    risk_merged['Group']
    .map(group_order)
)

risk_merged = (
    risk_merged
    .dropna(subset=['MineralHS', 'Group', 'RISKnew'])
    .sort_values(
        ['_group_order', 'RISKnew'],
        ascending=[True, False],
        kind='mergesort'
    )
    .drop(columns=['_group_order'])
    .reset_index(drop=True)
)

risk_merged['Rank'] = np.arange(
    1,
    len(risk_merged) + 1
)

risk_merged['Mineral'] = (
    risk_merged['MineralHS']
    .map(hs2name)
)

# 单一颜色：颜色和点大小不再编码风险值
mineral_risk_color = '#2F6B8A'

group_labels = {
    'Group 1': 'Export-dominated',
    'Group 2': 'Dual-dominated',
    'Group 3': 'Import-dominated'
}

# 创建图形
fig, ax = plt.subplots(
    figsize=(14, 10)
)

# 矿产风险三角散点及矿产标签
for idx, row in risk_merged.iterrows():
    x = row['Rank']
    risk_value = row['RISKnew']

    ax.scatter(
        x,
        risk_value,
        s=75,
        color=mineral_risk_color,
        marker='^',
        edgecolors='black',
        linewidths=0.6,
        zorder=3
    )

    ax.text(
        x,
        risk_value - 0.02,
        row['Mineral'],
        ha='center',
        va='top',
        fontsize=14
    )

# 各组竖向分界线：低饱和蓝灰色圆点线
for group in ['Group 1', 'Group 2', 'Group 3']:
    group_data = risk_merged[
        risk_merged['Group'] == group
    ]

    if group_data.empty:
        continue

    boundary = group_data['Rank'].max() + 0.5

    if group != 'Group 3':
        separator = ax.axvline(
            x=boundary,
            color='#7895A3',
            linestyle=(0, (1, 3.5)),
            linewidth=1.3,
            alpha=1.0,
            zorder=1
        )

        # 将短线端点设置为圆形，形成圆点效果
        separator.set_dash_capstyle('round')

# 主坐标轴设置
ax.set_ylabel(
    'Mineral risk',
    fontsize=14,
    fontweight='bold'
)

ax.set_xticks(
    risk_merged['Rank']
)

ax.set_xticklabels(
    risk_merged['Mineral'],
    fontsize=14,
    rotation=45,
    ha='right'
)

ax.set_ylim(0, 0.8)

ax.set_xlim(
    0,
    len(risk_merged) + 1.5
)

ax.tick_params(
    axis='both',
    labelsize=14,
    direction='out',
    length=4,
    width=0.8
)

ax.grid(False)

# 组内平均风险虚线及分类标签
for group, label in group_labels.items():
    group_data = risk_merged[
        risk_merged['Group'] == group
    ]

    if group_data.empty:
        continue

    mean_risk = (
        group_data['RISKnew'].mean()
    )

    xmin = (
        group_data['Rank'].min() - 0.5
    )

    xmax = (
        group_data['Rank'].max() + 0.5
    )

    midpoint = (xmin + xmax) / 2

    ax.hlines(
        mean_risk,
        xmin,
        xmax,
        colors='gray',
        linestyles='--',
        linewidth=1.5,
        zorder=2
    )

    ax.text(
        xmin + 0.4,
        mean_risk - 0.02,
        f'{mean_risk:.2f}',
        ha='center',
        va='bottom',
        fontsize=14
    )

    ax.text(
        midpoint,
        -0.08,
        label,
        ha='center',
        va='top',
        fontsize=14,
        fontweight='bold',
        transform=ax.get_xaxis_transform()
    )

# 延长第一组平均线至坐标轴起点
group1_data = risk_merged[
    risk_merged['Group'] == 'Group 1'
]

if not group1_data.empty:
    mean1 = (
        group1_data['RISKnew'].mean()
    )

    ax.hlines(
        mean1,
        0,
        group1_data['Rank'].min() - 0.5,
        colors='gray',
        linestyles='--',
        linewidth=1.5,
        zorder=1
    )

# 延长第三组平均线至坐标轴终点
group3_data = risk_merged[
    risk_merged['Group'] == 'Group 3'
]

if not group3_data.empty:
    mean3 = (
        group3_data['RISKnew'].mean()
    )

    xmax_axis = (
        len(risk_merged) + 1.5
    )

    ax.hlines(
        mean3,
        group3_data['Rank'].max() + 0.5,
        xmax_axis,
        colors='gray',
        linestyles='--',
        linewidth=1.5,
        zorder=1
    )

# 只保留组内平均风险和矿产风险图例
legend_elements = [
    Line2D(
        [],
        [],
        color='gray',
        linestyle='--',
        linewidth=1.5,
        label='Group mean risk'
    ),
    Line2D(
        [],
        [],
        color='black',
        marker='^',
        linestyle='None',
        markersize=12,
        markerfacecolor=mineral_risk_color,
        markeredgecolor='black',
        label='Mineral risk'
    )
]

ax.legend(
    handles=legend_elements,
    loc='upper center',
    bbox_to_anchor=(0.5, 1.08),
    ncol=2,
    frameon=False,
    fontsize=14
)

# 去掉顶部和右侧边框
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

# 调整布局
plt.tight_layout(
    rect=[0, 0.07, 1, 0.95]
)

# 保存图片
plt.savefig(
    'outputs/figures/图1-三分类-2023年风险.svg',
    dpi=600,
    bbox_inches='tight'
)

# 展示图片
plt.show()

