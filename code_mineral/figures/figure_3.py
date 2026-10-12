# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
# -*- coding: utf-8 -*-
import os
import math
import pandas as pd
import numpy as np
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.colorbar import ColorbarBase
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D
from shapely.geometry import Point

# ── 全局样式 ───────────────────────────────────────
TEXT_SIZE = 12  # 所有文字统一大小

plt.rcParams.update({
    'font.family': 'Arial',
    'font.sans-serif': ['Arial', 'Helvetica', 'DejaVu Sans'],
    'axes.unicode_minus': False,
    'axes.edgecolor': 'black',
    'axes.linewidth': 0.8,
    'axes.titlesize': TEXT_SIZE,
    'axes.labelsize': TEXT_SIZE,
    'xtick.labelsize': TEXT_SIZE,
    'ytick.labelsize': TEXT_SIZE,
    'legend.fontsize': TEXT_SIZE,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    'savefig.dpi': 300,
    'axes.grid': False
})

times_font = fm.FontProperties(family='Arial', size=TEXT_SIZE)

# ── 路径配置 ──────────────────────────────────────
base_input    = 'data/processed/'
output_folder = 'outputs/figures/'
world_geojson_path = (
    'data/raw/world_boundaries/全球.geojson'
)
border_geojson_path = (
    'data/raw/world_boundaries/全球国界.geojson'
)
iso3_path = os.path.join(base_input, '国家ISO3.xlsx')

# ── 世界地图（方案 A：新 GeoJSON + Excel ISO3 对应关系） ─────────
world = gpd.read_file(world_geojson_path)
national_borders = gpd.read_file(border_geojson_path)

for layer_name, layer in [('全球.geojson', world),
                          ('全球国界.geojson', national_borders)]:
    if layer.crs is None:
        layer.set_crs(epsg=4326, inplace=True)
    else:
        layer.to_crs(epsg=4326, inplace=True)

required_geo_cols = {'SOC', 'NAME_CHN', 'NAME_ENG', 'geometry'}
missing_geo_cols = required_geo_cols.difference(world.columns)
if missing_geo_cols:
    raise KeyError(
        f'全球.geojson 缺少必要字段: {sorted(missing_geo_cols)}'
    )

# 国家ISO3.xlsx 是本项目国家代码的权威来源。
iso3_ref = pd.read_excel(
    iso3_path,
    sheet_name='Sheet2',
    dtype={'ISO': str, 'Country': str, 'Continent': str, '中文': str}
)
required_iso_cols = {'ISO', 'Country', '中文'}
missing_iso_cols = required_iso_cols.difference(iso3_ref.columns)
if missing_iso_cols:
    raise KeyError(
        f'国家ISO3.xlsx 缺少必要字段: {sorted(missing_iso_cols)}'
    )

iso3_ref['ISO'] = iso3_ref['ISO'].str.strip()
iso3_ref['中文'] = iso3_ref['中文'].str.strip()
if iso3_ref['ISO'].duplicated().any():
    duplicated_iso = sorted(
        iso3_ref.loc[iso3_ref['ISO'].duplicated(keep=False), 'ISO']
        .dropna().unique()
    )
    raise ValueError(f'国家ISO3.xlsx 中存在重复 ISO 代码: {duplicated_iso}')

excel_iso3_codes = set(iso3_ref['ISO'].dropna())

# GeoJSON 的 SOC 与项目 Excel 代码体系不一致时，以 Excel 为准。
# 这里是逐一核对两个数据集后确认的等价关系。
geo_soc_to_excel_iso3 = {
    'SDN': 'SUD',  # 苏丹
    'SRB': 'SER',  # 塞尔维亚
    'MNE': 'MNT',  # 黑山
    'COD': 'ZAR',  # 刚果民主共和国
    'ANT': 'CUW',  # 库拉索
}
missing_mapping_targets = (
    set(geo_soc_to_excel_iso3.values()) - excel_iso3_codes
)
if missing_mapping_targets:
    raise ValueError(
        '以下目标代码不在国家ISO3.xlsx 中: '
        f'{sorted(missing_mapping_targets)}'
    )

world['SOC'] = world['SOC'].astype('string').str.strip()
world['MAP_ISO3'] = world['SOC'].replace(geo_soc_to_excel_iso3)

# 新 GeoJSON 中存在自相交、嵌套壳等无效面。
# dissolve 会执行拓扑合并，因此必须先修复几何。
world['geometry'] = world.geometry.make_valid()
if (~world.geometry.is_valid).any():
    invalid_names = world.loc[
        ~world.geometry.is_valid, ['SOC', 'NAME_CHN']
    ].to_dict('records')
    raise ValueError(f'修复后仍存在无效地图几何: {invalid_names}')

# 中国大陆和台湾区域在新数据中属于同一个 CHN MultiPolygon。
# 按 MAP_ISO3 合并，确保所有 CHN 几何统一继承 CHN 风险值。
if not (world['MAP_ISO3'] == 'CHN').any():
    raise ValueError('全球.geojson 中未找到 CHN 中国要素')
if (world['MAP_ISO3'] == 'TWN').any():
    raise ValueError('全球.geojson 中仍存在独立 TWN，请先核对地图数据')

world = (
    world.dropna(subset=['MAP_ISO3'])
    .dissolve(by='MAP_ISO3', as_index=False, aggfunc='first')
)

# ── 风险数据 & 配置 ──────────────────────────
risk_data_file = os.path.join(base_input, '贸易量风险合并结果-合并标准化.xlsx')
risk_data      = pd.read_excel(risk_data_file, sheet_name='Sheet1')
hs2name = (risk_data.drop_duplicates('MineralHS')[['MineralHS','Mineral']]
           .set_index('MineralHS')['Mineral'].to_dict())

industry_configs = {
    'solar': {'risk_file':'solar_国家风险.xlsx', 'hs_set':{8112,280490,261610,280450,2609,8107,2604,250510,2608,2606,2603,2601,2607}, 'bg_color':'darkorange'},
    'wind':  {'risk_file':'wind_国家风险.xlsx',  'hs_set':{2610,2605,2613,2846,2602,2608,2606,2603,2601,2607}, 'bg_color':'seagreen'},
    'evs':   {'risk_file':'evs_国家风险.xlsx',   'hs_set':{2504,283691,2614,2846,2602,2604,250510,2606,2603,2601,2607}, 'bg_color':'steelblue'},
}
ALL_MINERAL_HS = {
    8112, 280490, 261610, 280450, 2609, 8107, 2604, 250510, 2608,
    2606, 2603, 2601, 2607, 2610, 2605, 2613, 2846, 2602, 2504,
    283691, 2614,
}
RISK_COLUMNS = [
    'IN', 'HHI', 'distance', 'com_outer', 'competition',
    'Bilateral_pattern',
]
scatter_colors = {'solar':'darkorange','wind':'seagreen','evs':'steelblue'}
minerals = risk_data['Mineral'].unique()
c1 = plt.get_cmap('tab20').colors; c2 = plt.get_cmap('tab20b').colors
combined = list(c1) + list(c2)
mineral_colors = {m: combined[i % len(combined)] for i,m in enumerate(minerals)}

def calculate_country_mineral_risk(source):
    """按六项指标的行均值计算单种矿产的国家风险。"""
    required = {'node', *RISK_COLUMNS}
    missing = required.difference(source.columns)
    if missing:
        raise KeyError(f'矿产风险文件缺少字段: {sorted(missing)}')
    values = source[RISK_COLUMNS].mean(axis=1)
    values.index = source['node'].astype(str).str.strip()
    return values

def calculate_mean_mineral_risk(per_mineral, countries, expected_count=21):
    """缺失国家—矿产组合按0计入，固定除以21计算国家矿产风险均值。"""
    if len(per_mineral) != expected_count:
        raise ValueError(
            f'预期{expected_count}种矿产，实际{len(per_mineral)}种'
        )
    country_index = pd.Index(pd.Series(countries, dtype='string').str.strip())
    matrix = pd.DataFrame(index=country_index)
    for hs, values in per_mineral.items():
        matrix[str(hs)] = values.reindex(country_index, fill_value=0.0)
    return matrix.fillna(0.0).sum(axis=1) / expected_count

def load_mean_mineral_risk(data_folder, hs_set, countries, year):
    """读取21种矿产年度文件并返回各国家的矿产风险均值。"""
    if len(hs_set) != 21:
        raise ValueError(f'矿产集合应为21种，实际为{len(hs_set)}种')
    per_mineral = {}
    for hs in sorted(hs_set):
        path = os.path.join(data_folder, f'标准化_{hs}_output.xlsx')
        if not os.path.exists(path):
            raise FileNotFoundError(f'未找到矿产风险文件: {path}')
        source = pd.read_excel(path, sheet_name=str(year))
        per_mineral[hs] = calculate_country_mineral_risk(source)
    return calculate_mean_mineral_risk(per_mineral, countries)

# — Top3 计算 —
def compute_top3(hs_list, data_folder, hs2name, topN, year):
    per = {}
    for h in hs_list:
        fp = os.path.join(data_folder, f'标准化_{h}_output.xlsx')
        if not os.path.exists(fp):
            continue
        tmp = pd.read_excel(fp, sheet_name=str(year))
        cols = ['node','IN','HHI','distance','com_outer','competition','Bilateral_pattern']
        if not set(cols[1:]).issubset(tmp.columns):
            continue
        tmp['sum'] = tmp[cols[1:]].mean(axis=1)
        per[h] = tmp.set_index('node')['sum']
    recs = []
    for c in topN:
        vals = {hs2name[h]: per[h].get(c, 0) for h in per}
        tot = sum(vals.values())
        items = sorted(vals.items(), key=lambda x: x[1], reverse=True)[:3] if tot > 0 else []
        while len(items) < 3:
            items.append((None, 0))
        row = [c]
        for nm, v in items:
            row.append(nm)
            row.append(v / tot if tot > 0 else 0)
        recs.append(row)
    return pd.DataFrame(
        recs,
        columns=['Country','Top1','R1','Top2','R2','Top3','R3']
    ).set_index('Country')

# ── 读入风险表 ───────────────────────────────
risk_dfs = {}
for ind, cfg in industry_configs.items():
    df = pd.read_excel(
        os.path.join(base_input, cfg['risk_file']),
        sheet_name='Sheet1',
        index_col=0
    )
    df.index.name = 'country'
    df.columns = df.columns.map(str)
    risk_dfs[ind] = df

year_map = 2023
mean_mineral_risk = load_mean_mineral_risk(
    os.path.join(base_input, '国家风险汇总标准化'),
    ALL_MINERAL_HS,
    iso3_ref['ISO'].dropna(),
    year_map,
)

# ── 修正点 1：图例标签与实际分类对应 ──────────────────
# pandas.quantile 默认按从低到高分段，因此分位数区间本身就是从"低风险"到"高风险"递增。
# 为确保图例文字与颜色深浅（深色=高风险）严格匹配，这里显式按分位数升序定义标签，
# 并用等宽色带明确从浅到深表示风险从低到高。
# ★ 修改点：图例标签按最终推荐方案更新为五个新等级（低风险→高风险顺序保持不变）
risk_levels = ['Low risk', 'Medium-low risk', 'Medium risk', 'Medium-high risk', 'High risk']
quantiles = mean_mineral_risk.quantile([0.2, 0.4, 0.6, 0.8, 1.0]).values

world_map = world.merge(
    mean_mineral_risk.rename(f'risk{year_map}'),
    how='left',
    left_on='MAP_ISO3',
    right_index=True
)

def classify(val, q, labels):
    if math.isnan(val):
        return np.nan
    for i, label in enumerate(labels):
        if val <= q[i]:
            return label
    return labels[-1]

world_map['risk_group'] = world_map[f'risk{year_map}'].apply(
    lambda x: classify(x, quantiles, risk_levels)
)

# 颜色由浅到深严格对应 risk_levels 由低到高（低风险=浅色，高风险=深色）
color_dict = {
    'Low risk':  '#deebf7',
    'Medium-low risk':       '#9ecae1',
    'Medium risk':  '#6baed6',
    'Medium-high risk':      '#3182bd',
    'High risk': '#08306b',
}

# ── 首都经纬度 ───────────────────────────────
capital_coords = {
    'CAN': (-75.6972, 45.4215),
    'DEU': (13.4050, 52.5200),
    'JPN': (139.6917, 35.6895),
    'CHN': (116.4074, 39.9045),
    'KOR': (126.9780, 37.5665),
    'VNM': (105.8342, 21.0278),
    'IND': (77.2090, 28.6139),
    'MYS': (101.6869, 3.1390),
    'IDN': (106.8650, -6.1751),
    'BHR': (50.58605, 26.22852),
    'OMN': (58.5922, 23.6105),
    'EGY': (31.2357, 30.0444),
    'NLD': (4.9041, 52.3676),
    'TUR': (32.8597, 39.9334),
    'USA': (-77.0369, 38.9072),
    'FRA': (2.3522, 48.8566),
    'ARE': (54.3773, 24.4539),
    'ESP': (-3.7038, 40.4168),
    'BEL': (4.3517, 50.8503),
    'GBR': (-0.1276, 51.5072),
}
cap_df = pd.DataFrame.from_dict(capital_coords, orient='index', columns=['lon','lat'])
capitals = gpd.GeoDataFrame(
    cap_df,
    geometry=gpd.points_from_xy(cap_df.lon, cap_df.lat),
    crs="EPSG:4326"
)

# ── 绘图主体 ─────────────────────────────────
fig = plt.figure(figsize=(12, 7))
ax_map = fig.add_axes([0, 0, 1, 1])

# 地图填色
for grp, col in color_dict.items():
    world_map[world_map['risk_group'] == grp].plot(
        ax=ax_map, color=col, edgecolor='gray', linewidth=0.5
    )
national_borders.plot(ax=ax_map, color='lightgray', linewidth=0.3)
ax_map.axis('off')

# 地图风险图例：竖直五段色条（低风险在下，高风险在上）
risk_groups = list(color_dict.keys())
risk_cmap = ListedColormap(
    [color_dict[group] for group in risk_groups],
    name='mean_mineral_risk'
)
risk_boundaries = np.arange(len(risk_groups) + 1)
risk_norm = BoundaryNorm(risk_boundaries, risk_cmap.N)

# 使用地图轴坐标定位，保持原图例所在的左下区域不变
cax_risk = ax_map.inset_axes([0.10, 0.30, 0.018, 0.20])
risk_colorbar = ColorbarBase(
    cax_risk,
    cmap=risk_cmap,
    norm=risk_norm,
    boundaries=risk_boundaries,
    ticks=np.arange(len(risk_groups)) + 0.5,
    orientation='vertical',
    drawedges=True,
    spacing='uniform'
)
risk_colorbar.ax.set_yticklabels(risk_groups, fontsize=TEXT_SIZE)
risk_colorbar.ax.yaxis.set_ticks_position('right')
risk_colorbar.ax.tick_params(length=0, pad=4)
risk_colorbar.ax.set_title(
    'Mean mineral risk',
    fontsize=TEXT_SIZE,
    loc='left',
    pad=5
)
risk_colorbar.outline.set_edgecolor('0.35')
risk_colorbar.outline.set_linewidth(0.6)
risk_colorbar.dividers.set_color('white')
risk_colorbar.dividers.set_linewidth(0.8)

# ★ 修改点：子图标签 a（热力地图，位于地图左上角）
ax_map.text(
    0.04, 0.98, 'a',
    transform=ax_map.transAxes,
    ha='left', va='top',
    fontsize=TEXT_SIZE + 6, fontweight='bold',
    fontproperties=fm.FontProperties(family='Arial',
                                      size=TEXT_SIZE + 6, weight='bold')
)

# ── 插入堆叠柱 + 散点(双绘制) + 连线 ─────────────────
top16 = ['DEU','NLD','CHN','KOR','JPN','MYS','IDN','IND','FRA','ESP','BEL','TUR','ARE','CAN','USA','GBR']
years = [2000, 2010, 2023]
composition = {
    ind: {
        yr: compute_top3(
            cfg['hs_set'],
            os.path.join(base_input, '国家风险汇总标准化'),
            hs2name, top16, yr
        )
        for yr in years
    }
    for ind, cfg in industry_configs.items()
}

pos = [(x, 1.1) for x in np.linspace(-0.1, 1.1, 5)] + \
      [(1.1, y) for y in np.linspace(0.8, 0.2, 3)] + \
      [(x, -0.1) for x in np.linspace(-0.1, 1.1, 5)] + \
      [(-0.1, y) for y in np.linspace(0.8, 0.2, 3)]
w_frac, h_frac = 0.18, 0.18
pairs = [(ind, yr) for ind in industry_configs for yr in years]
labels = [str(y) for y in years] * 3

# ── 修正点 2 & 3：统一右轴(Risk)刻度 ──────────────────
# 原代码里 mx = np.nanmax(rvals) 是"每个国家自己的"最大值，导致不同子图右轴
# 0.2/0.4 刻度所代表的真实 Risk 数值不一致，无法跨国横向比较。
# 这里改为在绘图前，一次性遍历所有 16 个国家 × 3 产业 × 3 年份的组合，
# 取全局最大值 global_mx，所有子图统一使用同一个右轴范围 (0, global_mx*1.5)。
all_rvals = []
for iso in top16:
    for ind, yr in pairs:
        if iso in risk_dfs[ind].index and str(yr) in risk_dfs[ind].columns:
            v = risk_dfs[ind].at[iso, str(yr)]
            if not (isinstance(v, float) and math.isnan(v)):
                all_rvals.append(v)
global_mx = max(all_rvals) if all_rvals else 1
global_ylim = global_mx * 1.5

# ★ 修改点：用于放置子图标签 b 的标记（只在第一个插入的子图上标注一次）
b_label_placed = False

for iso, (fx, fy) in zip(top16, pos):
    sub = world_map[world_map['MAP_ISO3'] == iso]
    if sub.empty:
        continue

    ax_ins = fig.add_axes([fx - w_frac/2, fy - h_frac/2, w_frac, h_frac],
                           zorder=10, facecolor='white')

    # 背景区与产业标签
    for start, end, label, col in [
        (-0.5, 2.5, 'Solar', industry_configs['solar']['bg_color']),
        (2.5, 5.5, 'Wind', industry_configs['wind']['bg_color']),
        (5.5, 8.5, 'EVs', industry_configs['evs']['bg_color'])
    ]:
        ax_ins.axvspan(start, end, color=col, alpha=0.2)
        ax_ins.text(
            (start + end) / 2, 0.8, label,
            transform=ax_ins.get_xaxis_transform(),
            ha='center', va='bottom',
            fontsize=TEXT_SIZE, fontproperties=times_font
        )

    # 堆叠柱
    for k, (ind, yr) in enumerate(pairs):
        comp = composition[ind][yr].loc[iso]
        bot = 0
        for tcol, rcol in [('Top1','R1'),('Top2','R2'),('Top3','R3')]:
            nm, vl = comp[tcol], comp[rcol]
            ax_ins.bar(
                k, vl, bottom=bot, width=0.9,
                color=mineral_colors.get(nm, '#CCCCCC'),
                edgecolor='k', linewidth=0.3
            )
            bot += vl

    # 坐标与标题
    ax_ins.set_xticks(range(len(pairs)))
    ax_ins.set_xticklabels(labels, rotation=45, ha='right', fontsize=TEXT_SIZE)
    ax_ins.set_ylim(0, 1)
    ax_ins.set_yticks([0, 0.3, 0.6])
    # ★ 修改点：柱状图左轴标签改为 "Share of total risk"
    ax_ins.set_ylabel('Share of total risk(%)', fontsize=TEXT_SIZE)
    ax_ins.set_title(iso, fontsize=TEXT_SIZE)
    for sp in ['top', 'right']:
        ax_ins.spines[sp].set_visible(False)

    # ★ 修改点：在第一个柱状图子图外圈左上角标注 b（代表所有外圈柱状图这一类子图）
    if not b_label_placed:
        ax_ins.text(
            -0.35, 1.25, 'b',
            transform=ax_ins.transAxes,
            ha='left', va='top',
            fontsize=TEXT_SIZE + 6, fontweight='bold',
            fontproperties=fm.FontProperties(family='Arial',
                                              size=TEXT_SIZE + 6, weight='bold')
        )
        b_label_placed = True

    # 双坐标散点1：Risk 原始值（次轴）— 现在所有子图共用同一个 global_ylim
    ax2 = ax_ins.twinx()
    rvals = [
        risk_dfs[ind].at[iso, str(yr)]
        if iso in risk_dfs[ind].index and str(yr) in risk_dfs[ind].columns else np.nan
        for ind, yr in pairs
    ]
    ax2.set_ylim(0, global_ylim)
    for k, rv in enumerate(rvals):
        if not np.isnan(rv):
            ax2.scatter(
                k, rv,
                color=scatter_colors[pairs[k][0]],
                s=20, edgecolor='black',
                linewidth=0.3, zorder=20
            )
    ax2.patch.set_alpha(0)
    # ★ 修改点：散点图右轴标签改为 "Industry risk"
    ax2.set_ylabel('Industry risk', fontsize=TEXT_SIZE)

    # 双坐标散点2：归一化到主轴，同样用 global_ylim 保证跨国一致
    scaled = [rv / global_ylim for rv in rvals]
    for k, sp_ in enumerate(scaled):
        if not np.isnan(sp_):
            ax_ins.scatter(
                k, sp_,
                color=scatter_colors[pairs[k][0]],
                s=20, edgecolor='black',
                linewidth=0.3, zorder=20
            )

    # 连线
    ctr = sub.geometry.centroid.iloc[0]
    bbox = ax_ins.get_position()
    fx1 = bbox.x0 + bbox.width / 2
    fy1 = bbox.y0 + bbox.height / 2
    ax_map.annotate(
        "",
        xy=(ctr.x, ctr.y), xycoords='data',
        xytext=(fx1, fy1), textcoords=fig.transFigure,
        arrowprops=dict(arrowstyle='-', color='gray', linewidth=0.6)
    )

# 全局矿产图例
handles = [
    Line2D([0], [0], marker='s', color='w',
           markerfacecolor=mineral_colors[m],
           markersize=12, label=m)
    for m in minerals
]
fig.legend(
    handles=handles,
    loc='lower center',
    bbox_to_anchor=(0.5, 0.1),
    ncol=7,
    columnspacing=0.8,
    frameon=False,
    fontsize=TEXT_SIZE
)

# 保存并展示
os.makedirs(output_folder, exist_ok=True)

# 保留文字为可编辑文本，适合后期在 Illustrator/Inkscape 中修改
plt.rcParams['svg.fonttype'] = 'none'

# PNG
fig.savefig(
    os.path.join(
        output_folder,
        "国家产业风险-副轴散点+连线_16国家.png"
    ),
    dpi=600,
    bbox_inches='tight',
    pad_inches=0.05
)

# PDF
fig.savefig(
    os.path.join(
        output_folder,
        "国家产业风险-副轴散点+连线_16国家.pdf"
    ),
    dpi=600,
    format='pdf',
    bbox_inches='tight',
    pad_inches=0.05
)

# SVG
fig.savefig(
    os.path.join(
        output_folder,
        "国家产业风险-副轴散点+连线_16国家.svg"
    ),
    dpi=600,
    format='svg',
    bbox_inches='tight',
    pad_inches=0.05
)

plt.show()

print(
    "完成：PNG、PDF 和 SVG 文件已保存至：",
    output_folder
)
