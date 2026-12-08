import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import matplotlib as mpl
from matplotlib.patches import FancyBboxPatch
from matplotlib.path import Path
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D

# === Settings ===
input_folder = "data/processed"
risk_data_file = os.path.join(input_folder, '贸易量风险合并结果-合并标准化.xlsx')
data_file = os.path.join(input_folder, '2000-2023_矿产和产业.xlsx')

# === Read data ===
risk_data = pd.read_excel(risk_data_file, sheet_name="Sheet1", engine='openpyxl')

# 与图3保持一致的固定矿产顺序，避免因输入数据中的首次出现顺序变化而改变颜色
MINERAL_COLOR_ORDER = [
    'Co', 'Si', 'Gr', 'Ga+', 'RE', 'Cr', 'Li', 'Sn', 'Al', 'Ag', 'Ni',
    'Te', 'Fe', 'Mn', 'Ti', 'Se', 'Cu', 'Mo', 'Cd', 'Zn', 'Pb'
]
minerals = MINERAL_COLOR_ORDER

# 配色
c1 = plt.get_cmap('tab20').colors
c2 = plt.get_cmap('tab20b').colors
combined = list(c1) + list(c2)
mineral_colors = {m: combined[i % len(combined)] for i, m in enumerate(minerals)}

hs2name = (
    risk_data.drop_duplicates(subset=['MineralHS'])
    [['MineralHS', 'Mineral']]
        .set_index('MineralHS')['Mineral']
        .to_dict()
)
name2hs = {v: k for k, v in hs2name.items()}

# === Industry HS sets ===
solar_hs = {8112, 280490, 261610, 280450, 2609, 8107, 2604, 250510, 2608, 2606, 2603, 2601, 2607}
wind_hs = {2610, 2605, 2613, 2846, 2602, 2608, 2606, 2603, 2601, 2607}
evs_hs = [
    2504, 283691, 2614, 2846, 2602, 2604, 2605,
    250510, 2606, 2603, 2601, 2607
]
industry_hs = {'solar': solar_hs, 'wind': wind_hs, 'evs': evs_hs}

# === Style ===
mpl.rcParams.update({
    "font.family": "Arial",
    "font.size": 8,
    "axes.linewidth": 0.8,
    "axes.edgecolor": "black",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "legend.frameon": False,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "savefig.dpi": 300,
})

# === Load summary ===
summary_df = pd.read_excel(data_file, sheet_name='summary', engine='openpyxl')
xls = pd.ExcelFile(data_file, engine='openpyxl')
years = list(range(2000, 2024))
year_idx = {y: i for i, y in enumerate(years)}

milestone_years = [2000, 2005, 2010, 2015, 2020, 2023]

colors = {'solar': 'darkorange', 'wind': 'seagreen', 'evs': 'steelblue'}
titles = {
    'solar': 'Solar industry',
    'wind': 'Wind industry',
    'evs': 'EV industry'
}


# === 收集数据函数（添加平均风险信息）===
def collect_industry_data(industry_name):
    """收集产业数据，包含每年的平均风险值"""
    industry_data = {}
    for year in milestone_years:
        try:
            df_year = pd.read_excel(xls, sheet_name=str(year))
            minerals_in_industry = []

            # 获取该年份的产业平均风险
            mean_risk = summary_df.loc[summary_df['year'] == year, f"{industry_name}_mean"].iloc[0]

            for _, row in df_year.iterrows():
                mineral = row['Mineral']
                hs_code = name2hs.get(mineral)
                if hs_code in industry_hs[industry_name]:
                    adjusted_risk = row.get(f"{industry_name}_diff", 0)
                    if pd.notna(adjusted_risk):
                        final_risk = mean_risk + adjusted_risk
                        minerals_in_industry.append({
                            'mineral': mineral,
                            'risk': final_risk,
                            'mean_risk': mean_risk  # 添加平均风险
                        })

            minerals_in_industry = sorted(minerals_in_industry, key=lambda x: x['risk'], reverse=True)
            industry_data[year] = minerals_in_industry
        except Exception as e:
            print(f"Warning: {industry_name} {year}: {e}")
            industry_data[year] = []
    return industry_data


# === 筛选大于均值的矿产 ===
def filter_minerals_above_mean(industry_data):
    """筛选出在任意年份中风险大于均值的矿产集合"""
    minerals_above_mean = set()

    for year, minerals_list in industry_data.items():
        for mineral_info in minerals_list:
            if mineral_info['risk'] > mineral_info['mean_risk']:
                minerals_above_mean.add(mineral_info['mineral'])

    return minerals_above_mean


# === 绘制桑基图（修改版：只显示高于均值的矿产，高度=风险-均值）===
def draw_sankey(ax, industry_data, industry_name, mineral_colors, title, industry_color):
    """
    绘制桑基图
    - 只显示在任意年份中风险大于均值的矿产
    - 矩形高度 = 矿产风险 - 产业平均风险
    """

    # 筛选出要显示的矿产
    minerals_to_show = filter_minerals_above_mean(industry_data)

    if len(minerals_to_show) == 0:
        print(f"No minerals above mean for {industry_name}")
        return

    print(f"{industry_name}: {len(minerals_to_show)} minerals above mean: {minerals_to_show}")

    years = sorted(industry_data.keys())
    n_years = len(years)
    if n_years == 0:
        return

    # 横向布局
    x_start = 0.12
    x_end = 0.88
    x_positions = np.linspace(x_start, x_end, n_years)

    # === 纵轴固定范围 ===
    y_min, y_max = 0, 0.4  # 调整范围以适应差值

    # === 构建每年矿产的纵向布局 ===
    mineral_y_positions = {}
    for year in years:
        minerals = industry_data[year]
        if len(minerals) == 0:
            continue

        # 只保留要显示的矿产，并计算risk - mean
        filtered_minerals = []
        for mineral_info in minerals:
            if mineral_info['mineral'] in minerals_to_show:
                risk_diff = mineral_info['risk'] - mineral_info['mean_risk']
                if risk_diff > 0:  # 只显示正值
                    filtered_minerals.append({
                        'mineral': mineral_info['mineral'],
                        'height': risk_diff,  # 高度 = 风险 - 均值
                        'risk': mineral_info['risk']
                    })

        if len(filtered_minerals) == 0:
            continue

        # 按高度排序（从大到小）
        filtered_minerals = sorted(filtered_minerals, key=lambda x: x['height'], reverse=True)

        gap = 0.001  # 固定间距

        # 计算总高度
        total_height = sum([m['height'] for m in filtered_minerals]) + gap * (len(filtered_minerals) - 1)

        current_y = total_height
        for mineral_info in filtered_minerals:
            mineral_name = mineral_info['mineral']
            height = mineral_info['height']
            y_center = current_y - height / 2

            if year not in mineral_y_positions:
                mineral_y_positions[year] = {}
            mineral_y_positions[year][mineral_name] = {
                'y_center': y_center,
                'height': height,
                'risk': mineral_info['risk']
            }

            current_y -= (height + gap)

    # === 绘制流线 ===
    for i in range(len(years) - 1):
        year1 = years[i]
        year2 = years[i + 1]
        if year1 not in mineral_y_positions or year2 not in mineral_y_positions:
            continue

        x1 = x_positions[i] + 0.012
        x2 = x_positions[i + 1] - 0.012

        minerals1 = set(mineral_y_positions[year1].keys())
        minerals2 = set(mineral_y_positions[year2].keys())
        common_minerals = minerals1 & minerals2

        for mineral in common_minerals:
            pos1 = mineral_y_positions[year1][mineral]
            pos2 = mineral_y_positions[year2][mineral]

            y1_top = pos1['y_center'] + pos1['height'] / 2
            y1_bottom = pos1['y_center'] - pos1['height'] / 2
            y2_top = pos2['y_center'] + pos2['height'] / 2
            y2_bottom = pos2['y_center'] - pos2['height'] / 2

            verts_top = [
                (x1, y1_top),
                (x1 + (x2 - x1) * 0.4, y1_top),
                (x1 + (x2 - x1) * 0.6, y2_top),
                (x2, y2_top),
            ]
            verts_bottom = [
                (x2, y2_bottom),
                (x1 + (x2 - x1) * 0.6, y2_bottom),
                (x1 + (x2 - x1) * 0.4, y1_bottom),
                (x1, y1_bottom),
            ]
            verts = verts_top + verts_bottom + [verts_top[0]]
            codes = [Path.MOVETO] + [Path.CURVE4] * 3 + [Path.LINETO] + [Path.CURVE4] * 3 + [Path.CLOSEPOLY]

            path = Path(verts, codes)
            patch = mpatches.PathPatch(
                path,
                facecolor=mineral_colors.get(mineral, 'gray'),
                alpha=0.25,
                edgecolor='none',
                zorder=1
            )
            ax.add_patch(patch)

    # === 绘制矩形节点 ===
    node_width = 0.024
    for i, year in enumerate(years):
        x = x_positions[i]
        if year not in mineral_y_positions:
            continue
        for mineral_name, pos_info in mineral_y_positions[year].items():
            y_center = pos_info['y_center']
            height = pos_info['height']
            rect = FancyBboxPatch(
                (x - node_width / 2, y_center - height / 2),
                node_width, height,
                boxstyle="round,pad=0.001",
                facecolor=mineral_colors.get(mineral_name, 'gray'),
                edgecolor='white',
                linewidth=0.8,
                alpha=0.85,
                zorder=3
            )
            ax.add_patch(rect)

    # === 添加标签 ===
    if years[0] in mineral_y_positions:
        for mineral_name, pos_info in mineral_y_positions[years[0]].items():
            y_center = pos_info['y_center']
            if industry_name == 'solar' and mineral_name in {'Fe', 'Ga+'}:
                # 图 b 左侧 Fe 和 Ga+ 用短引线错开标注。
                label_y = {'Fe': 0.018, 'Ga+': 0.006}[mineral_name]
                ax.annotate(
                    mineral_name,
                    xy=(x_start - node_width / 2, y_center),
                    xytext=(x_start - 0.035, label_y),
                    fontsize=7, va='center', ha='right', color='black',
                    family='Arial', zorder=4,
                    arrowprops=dict(arrowstyle='-', color='black', lw=0.6,
                                    shrinkA=0, shrinkB=0)
                )
            elif industry_name == 'evs' and mineral_name == 'Li':
                # 图 d 左侧 Li 用短引线指向对应节点。
                ax.annotate(
                    mineral_name,
                    xy=(x_start - node_width / 2, y_center),
                    xytext=(x_start - 0.035, max(y_center + 0.008, 0.008)),
                    fontsize=7, va='center', ha='right', color='black',
                    family='Arial', zorder=4,
                    arrowprops=dict(arrowstyle='-', color='black', lw=0.6,
                                    shrinkA=0, shrinkB=0)
                )
            else:
                ax.text(x_start - 0.02, y_center, mineral_name,
                        fontsize=7, va='center', ha='right', color='black',
                        family='Arial', zorder=4)

    if years[-1] in mineral_y_positions:
        for mineral_name, pos_info in mineral_y_positions[years[-1]].items():
            y_center = pos_info['y_center']
            if industry_name == 'wind' and mineral_name in {'Fe', 'Al'}:
                # 图 c 中 Fe 和 Al 的节点很薄，用短引线错开标注以避免重叠。
                label_y = {'Fe': 0.018, 'Al': 0.006}[mineral_name]
                ax.annotate(
                    mineral_name,
                    xy=(x_end + node_width / 2, y_center),
                    xytext=(x_end + 0.035, label_y),
                    fontsize=7, va='center', ha='left', color='black',
                    family='Arial', zorder=4,
                    arrowprops=dict(arrowstyle='-', color='black', lw=0.6,
                                    shrinkA=0, shrinkB=0)
                )
            elif industry_name == 'solar' and mineral_name == 'Se':
                # 图 b 右侧 Se 用短引线指向对应节点。
                ax.annotate(
                    mineral_name,
                    xy=(x_end + node_width / 2, y_center),
                    xytext=(x_end + 0.035, max(y_center + 0.008, 0.008)),
                    fontsize=7, va='center', ha='left', color='black',
                    family='Arial', zorder=4,
                    arrowprops=dict(arrowstyle='-', color='black', lw=0.6,
                                    shrinkA=0, shrinkB=0)
                )
            else:
                ax.text(x_end + 0.02, y_center, mineral_name,
                        fontsize=7, va='center', ha='left', color='black',
                        family='Arial', zorder=4)

    # === 坐标轴设置 ===
    ax.set_xlim(0, 1)
    ax.set_ylim(y_min, y_max)
    ax.set_xticks(x_positions)
    ax.set_xticklabels([str(y) for y in years], fontsize=8, rotation=45, ha='right')
    ax.set_ylabel("Contribution to industry risk", fontsize=8, labelpad=4)
    ax.set_yticks(np.linspace(y_min, y_max, 7))
    ax.set_yticklabels([f"{v:.2f}" for v in np.linspace(y_min, y_max, 7)], fontsize=8)
    ax.set_title(title, loc='left', fontsize=9, fontweight='normal', pad=6)
    ax.set_xlabel("Year", fontsize=8)
    ax.spines['left'].set_visible(True)
    ax.spines['bottom'].set_visible(True)
    ax.grid(False)


# === 主程序 ===
fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=False)
fig.subplots_adjust(left=0.08, right=0.86, bottom=0.10, top=0.92,
                    hspace=0.40, wspace=0.30)

# --- (a) Average Industry Risk ---
ax0 = axes[0, 0]
for ind in ['solar', 'wind', 'evs']:
    df_m = summary_df[['year', f"{ind}_mean"]].sort_values('year')
    ax0.plot([year_idx[y] for y in df_m['year']], df_m[f"{ind}_mean"],
             label=titles[ind], color=colors[ind], lw=1.5, marker='o')
ax0.set_title("Industry risk", loc='left', fontsize=9, pad=6)
ax0.text(-0.12, 1.06, 'a', transform=ax0.transAxes,
         ha='left', va='bottom', fontsize=12, fontweight='bold')
ax0.set_ylabel("Risk", fontsize=8)
ax0.set_ylim(0.18, 0.3)
ax0.set_xticks(list(range(len(years))))
ax0.set_xticklabels(years, rotation=45, ha='right')
ax0.legend(frameon=False, prop={'family': 'Arial', 'size': 8}, loc='upper left')

# --- (b)-(d) 桑基图 ---
industries = ['solar', 'wind', 'evs']
for idx, ind in enumerate(industries):
    ax = axes[(idx + 1) // 2, (idx + 1) % 2]
    print(f"\nProcessing {ind} Sankey diagram...")
    industry_data = collect_industry_data(ind)
    draw_sankey(ax, industry_data, ind, mineral_colors,
                titles[ind], colors[ind])
    ax.text(-0.12, 1.06, chr(98 + idx), transform=ax.transAxes,
            ha='left', va='bottom', fontsize=12, fontweight='bold')

# # --- 图例：只显示出现在图中的矿产，使用桑基图常用矩形色块 ---
# # 收集所有三个产业中高于均值的矿产
# all_minerals_shown = set()
# for ind in industries:
#     industry_data = collect_industry_data(ind)
#     all_minerals_shown.update(filter_minerals_above_mean(industry_data))
#
# # 使用 Rectangle 明确创建矩形图例句柄，避免显示为圆点
# legend_elements = [
#     mpatches.Rectangle(
#         (0, 0), 1, 1,
#         facecolor=mineral_colors[m],
#         edgecolor='white',
#         linewidth=0.8,
#         alpha=0.85,
#         label=m
#     )
#     for m in sorted(all_minerals_shown)
# ]

# fig.legend(
#     handles=legend_elements,
#     loc='center left',
#     bbox_to_anchor=(0.895, 0.5),
#     frameon=False,
#     title="Minerals",
#     fontsize=10,          # 图例条目字号
#     title_fontsize=10,     # 图例标题字号
#     handlelength=1.4,
#     handleheight=1.0,
#     handletextpad=0.6,
#     borderaxespad=0,
#     labelspacing=0.5
# )

plt.tight_layout(rect=[0, 0.02, 0.86, 1])

# === 保存为 SVG、PNG 和 PDF ===
output_dir = "outputs/figures"
os.makedirs(output_dir, exist_ok=True)

# SVG 中保留可编辑文字
mpl.rcParams["svg.fonttype"] = "none"

base_name = "图2产业风险演变_高于均值矿产"

# 保存 PDF
fig.savefig(
    os.path.join(output_dir, f"{base_name}.pdf"),
    format="pdf",
    bbox_inches="tight",
    dpi=600,
    pad_inches=0.05
)

# 保存 SVG
fig.savefig(
    os.path.join(output_dir, f"{base_name}.svg"),
    format="svg",
    dpi=600,
    bbox_inches="tight",
    pad_inches=0.05
)

# 保存 PNG
fig.savefig(
    os.path.join(output_dir, f"{base_name}.png"),
    format="png",
    dpi=600,
    bbox_inches="tight",
    pad_inches=0.05
)

print(f"Figure saved to: {output_dir}")

plt.show()
