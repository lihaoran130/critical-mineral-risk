# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import matplotlib
matplotlib.use('Agg')  # 必须放在 pyplot 前

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline
from matplotlib.lines import Line2D

# =========================================================
# Nature Communications 风格设置：统一使用 Arial
# =========================================================
plt.style.use('seaborn-v0_8-white')

plt.rcParams.update({
    'font.family': 'Arial',
    'font.sans-serif': ['Arial', 'Helvetica', 'DejaVu Sans'],
    'axes.edgecolor': 'black',
    'axes.linewidth': 0.8,
    'axes.labelsize': 14,
    'axes.titlesize': 14,
    'legend.fontsize': 14,
    'axes.titleweight': 'bold',
    'axes.labelweight': 'bold',
    'xtick.labelsize': 14,
    'ytick.labelsize': 14,
    'pdf.fonttype': 42,
    'ps.fonttype': 42,
    'svg.fonttype': 'none',       # SVG文字保持可编辑
    'axes.unicode_minus': False,
    'savefig.dpi': 600
})

# =========================================================
# 读取数据
# =========================================================
df = pd.read_excel(
    "data/processed/初步结果/贸易量风险合并结果-合并标准化.xlsx",
    sheet_name='Sheet1'
)

# 按年份分组并计算平均值
df_grouped = (
    df.groupby('year', as_index=False)[
        ['RISKnew', 'Import', 'MC', 'MV']
    ].mean()
)

# 提取变量
x = df_grouped['year'].to_numpy()
y = df_grouped['Import'].to_numpy()
z = df_grouped['RISKnew'].to_numpy()

# =========================================================
# 配色
# =========================================================
colors = {
    'main': 'YlGnBu',
    'curve_xy': '#A6D785',
    'curve_xz': '#FFCF7F',
    'curve_yz': '#F88F7A',
}

# =========================================================
# 创建三维图
# =========================================================
fig = plt.figure(figsize=(10, 7))
ax = fig.add_subplot(111, projection='3d')

fig.subplots_adjust(
    left=0.06,
    right=0.88,
    bottom=0.10,
    top=0.92
)

# =========================================================
# 主散点
# =========================================================
scatter = ax.scatter(
    x,
    y,
    z,
    color='#2F6B8A',
    s=55,
    edgecolors='k',
    linewidths=0.3,
    alpha=0.95,
    marker='o',
    depthshade=True
)

# =========================================================
# 投影散点
# =========================================================

# Year–Import 投影
ax.scatter(
    x,
    y,
    np.full_like(z, 0.2),
    color=colors['curve_xy'],
    alpha=0.6,
    marker='o',
    s=50
)

# Year–Risk 投影
ax.scatter(
    x,
    np.full_like(y, 1e11),
    z,
    color=colors['curve_xz'],
    alpha=0.6,
    marker='o',
    s=50
)

# Import–Risk 投影
ax.scatter(
    np.full_like(x, 2000),
    y,
    z,
    color=colors['curve_yz'],
    alpha=0.6,
    marker='o',
    s=50
)

# =========================================================
# 拟合平滑曲线函数
# =========================================================
def plot_smooth_curve(x_data, y_data, z_data, ax, plane_name):
    cs_y = CubicSpline(x_data, y_data)
    cs_z = CubicSpline(x_data, z_data)

    x_smooth = np.linspace(
        x_data.min(),
        x_data.max(),
        200
    )

    y_smooth = cs_y(x_smooth)
    z_smooth = cs_z(x_smooth)

    if plane_name == 'xy':
        ax.plot(
            x_smooth,
            y_smooth,
            np.full_like(x_smooth, 0.2),
            color=colors['curve_xy'],
            linewidth=2.5
        )

    elif plane_name == 'xz':
        ax.plot(
            x_smooth,
            np.full_like(x_smooth, 1e11),
            z_smooth,
            color=colors['curve_xz'],
            linewidth=2.5
        )

    elif plane_name == 'yz':
        ax.plot(
            np.full_like(x_smooth, 2000),
            y_smooth,
            z_smooth,
            color=colors['curve_yz'],
            linewidth=2.5
        )


# 绘制三条平滑曲线
plot_smooth_curve(x, y, z, ax, 'xy')
plot_smooth_curve(x, y, z, ax, 'xz')
plot_smooth_curve(x, y, z, ax, 'yz')

# =========================================================
# 坐标轴设置
# =========================================================
ax.set_xlabel(
    'Year',
    labelpad=10,
    fontsize=14,
    fontname='Arial',
    fontweight='bold'
)

ax.set_ylabel(
    'Import',
    labelpad=10,
    fontsize=14,
    fontname='Arial',
    fontweight='bold'
)

ax.set_zlabel(
    'Mean mineral risk',
    labelpad=10,
    fontsize=14,
    fontname='Arial',
    fontweight='bold'
)

ax.set_zlim(bottom=0.2)

# 三维坐标轴刻度字体
ax.tick_params(
    axis='both',
    labelsize=14
)

ax.zaxis.set_tick_params(
    labelsize=14
)

# 尝试将三维刻度标签统一为 Arial
for tick in ax.get_xticklabels():
    tick.set_fontname('Arial')

for tick in ax.get_yticklabels():
    tick.set_fontname('Arial')

for tick in ax.get_zticklabels():
    tick.set_fontname('Arial')

# =========================================================
# 图例
# =========================================================
legend_elements = [
    Line2D(
        [], [],
        color='#2F6B8A',
        marker='o',
        linestyle='None',
        markersize=7,
        markeredgecolor='black',
        markeredgewidth=0.3,
        label='Mean mineral risk'
    ),
    Line2D(
        [], [],
        color=colors['curve_xy'],
        linewidth=2.5,
        label='Year–imports'
    ),
    Line2D(
        [], [],
        color=colors['curve_xz'],
        linewidth=2.5,
        label='Year–mean risk'
    ),
    Line2D(
        [], [],
        color=colors['curve_yz'],
        linewidth=2.5,
        label='Imports–mean risk'
    ),
]

ax.legend(
    handles=legend_elements,
    loc='upper center',
    bbox_to_anchor=(0.5, 1.02),
    ncol=2,
    frameon=False,
    fontsize=14,
    prop={
        'family': 'Arial',
        'size': 14
    }
)

# =========================================================
# 输出路径
# =========================================================
output_dir = (
    "outputs/figures/"
)

base_name = "图1a-散点图统一Arial字体"

svg_path = output_dir + base_name + ".svg"
png_path = output_dir + base_name + ".png"
pdf_path = output_dir + base_name + ".pdf"

print("开始保存图片")

# SVG
plt.savefig(
    svg_path,
    format='svg',
    bbox_inches='tight',
    pad_inches=0.4
)

# PNG
plt.savefig(
    png_path,
    format='png',
    dpi=600,
    bbox_inches='tight',
    pad_inches=0.4
)

# PDF
plt.savefig(
    pdf_path,
    format='pdf',
    bbox_inches='tight',
    pad_inches=0.4
)

plt.close(fig)

print("SVG保存成功：", svg_path)
print("PNG保存成功：", png_path)
print("PDF保存成功：", pdf_path)
