# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
# -*- coding: utf-8 -*-
"""附图3a：2023年主要高风险国家的21种关键矿产Risk热图。

Risk严格沿用原图代码：对 IN、HHI、distance、com_outer、competition、
Bilateral_pattern 六项指标按行取算术平均值。热图颜色直接表示Risk原值。
"""

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


TEXT_SIZE = 8
YEAR = 2023

BASE_INPUT = Path(
    "data/processed"
)
RISK_DATA_FILE = BASE_INPUT / "贸易量风险合并结果-合并标准化.xlsx"
MINERAL_RISK_FOLDER = BASE_INPUT / "国家风险汇总标准化"
OUTPUT_FOLDER = Path(r"outputs/figures/")

TOP16 = [
    "DEU", "ARE", "CHN", "KOR", "JPN", "MYS", "IDN", "NLD",
    "TUR", "FRA", "ESP", "BEL", "IND", "CAN", "USA", "GBR",
]

# 用户指定的固定矿产展示顺序。
MINERAL_DISPLAY_ORDER = [
    "Al", "Cu", "Fe", "Pb", "RE", "Mn", "Ni", "Si", "Zn", "Cr",
    "Co", "Ga+", "Gr", "Li", "Mo", "Cd", "Se", "Ag", "Te", "Sn", "Ti",
]

# 六项指标及计算方式与原代码 compute_top3 完全一致。
RISK_COLUMNS = [
    "IN", "HHI", "distance", "com_outer", "competition",
    "Bilateral_pattern",
]

# 21种矿产来自原代码三个产业 hs_set 的并集；展示顺序由项目风险总表决定。
HS_SET = {
    8112, 280490, 261610, 280450, 2609, 8107, 2604, 250510, 2608,
    2606, 2603, 2601, 2607, 2610, 2605, 2613, 2846, 2602, 2504,
    283691, 2614,
}


mpl.rcParams.update({
    "font.family": "Arial",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": TEXT_SIZE,
    "axes.labelsize": TEXT_SIZE,
    "xtick.labelsize": TEXT_SIZE,
    "ytick.labelsize": TEXT_SIZE,
    "axes.unicode_minus": False,
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
})


def calculate_country_mineral_risk(source: pd.DataFrame) -> pd.Series:
    """按原代码的六指标算术平均值计算各国家/地区Risk。"""
    required = {"node", *RISK_COLUMNS}
    missing = required.difference(source.columns)
    if missing:
        raise KeyError(f"风险文件缺少字段: {sorted(missing)}")
    values = source[RISK_COLUMNS].mean(axis=1)
    values.index = source["node"].astype(str).str.strip()
    return values


def order_heatmap_matrix(
    matrix: pd.DataFrame,
    mineral_order: list[str] = MINERAL_DISPLAY_ORDER,
) -> pd.DataFrame:
    """固定矿产顺序，并按21种矿产风险均值降序排列国家。"""
    missing = [mineral for mineral in mineral_order if mineral not in matrix.index]
    extra = [mineral for mineral in matrix.index if mineral not in mineral_order]
    if missing or extra:
        raise ValueError(
            f"矿产名称与指定顺序不一致；缺少={missing}，额外={extra}"
        )
    ordered = matrix.reindex(mineral_order)
    if len(ordered.index) != 21:
        raise ValueError(f"热图必须包含21种矿产，实际为{len(ordered.index)}种")
    average_mineral_risk = ordered.mean(axis=0)
    country_order = average_mineral_risk.sort_values(
        ascending=False, kind="mergesort"
    ).index
    return ordered.loc[:, country_order]


def load_mineral_metadata() -> tuple[list[int], dict[int, str]]:
    risk_data = pd.read_excel(RISK_DATA_FILE, sheet_name="Sheet1")
    required = {"MineralHS", "Mineral"}
    missing = required.difference(risk_data.columns)
    if missing:
        raise KeyError(f"矿产风险总表缺少字段: {sorted(missing)}")

    metadata = risk_data[["MineralHS", "Mineral"]].dropna().copy()
    metadata["MineralHS"] = metadata["MineralHS"].astype(int)
    metadata = metadata.drop_duplicates("MineralHS", keep="first")
    metadata = metadata[metadata["MineralHS"].isin(HS_SET)]

    hs_order = metadata["MineralHS"].tolist()
    if set(hs_order) != HS_SET:
        missing_hs = sorted(HS_SET.difference(hs_order))
        raise ValueError(f"风险总表未找到以下MineralHS: {missing_hs}")
    hs2name = metadata.set_index("MineralHS")["Mineral"].astype(str).to_dict()
    return hs_order, hs2name


def load_risk_matrix(year: int = YEAR) -> pd.DataFrame:
    """读取真实年度数据，返回按指定规则排序后的16国Risk矩阵。"""
    hs_order, hs2name = load_mineral_metadata()
    displayed = pd.DataFrame(index=[hs2name[h] for h in hs_order], columns=TOP16)

    for hs in hs_order:
        path = MINERAL_RISK_FOLDER / f"标准化_{hs}_output.xlsx"
        if not path.exists():
            raise FileNotFoundError(f"未找到矿产风险文件: {path}")

        source = pd.read_excel(path, sheet_name=str(year))
        risk = calculate_country_mineral_risk(source)
        mineral = hs2name[hs]

        # 与原代码一致：目标国家不存在时按0处理，不新增或推算任何Risk值。
        displayed.loc[mineral] = [float(risk.get(country, 0.0)) for country in TOP16]

    displayed = displayed.astype(float)
    return order_heatmap_matrix(displayed)


def plot_figure(matrix: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(6.8, 6.2))
    fig.subplots_adjust(left=0.11, right=0.88, bottom=0.10, top=0.90)

    values = matrix.to_numpy(dtype=float)
    vmax = float(np.nanmax(values))
    image = ax.imshow(
        values,
        cmap="Blues",
        norm=mpl.colors.Normalize(vmin=0, vmax=vmax),
        aspect="auto",
        interpolation="nearest",
    )

    ax.set_xticks(np.arange(matrix.shape[1]), labels=matrix.columns)
    ax.set_yticks(np.arange(matrix.shape[0]), labels=matrix.index)
    ax.tick_params(axis="x", top=True, bottom=False, labeltop=True,
                   labelbottom=False, length=0, pad=4)
    ax.tick_params(axis="y", length=0, pad=4)
    ax.set_xlabel("Country", labelpad=8)
    ax.xaxis.set_label_position("top")
    ax.set_ylabel("Mineral")

    # 白色细网格用于精确辨认每个国家—矿产组合。
    ax.set_xticks(np.arange(-0.5, matrix.shape[1], 1), minor=True)
    ax.set_yticks(np.arange(-0.5, matrix.shape[0], 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=0.55)
    ax.tick_params(which="minor", bottom=False, left=False)

    # 单元格标注真实Risk；0值不标，避免视觉拥挤。
    threshold = vmax * 0.52
    for row in range(values.shape[0]):
        for col in range(values.shape[1]):
            value = values[row, col]
            if np.isfinite(value) and value > 0:
                ax.text(
                    col, row, f"{value:.3f}",
                    ha="center", va="center", fontsize=5.5,
                    color="white" if value >= threshold else "#202020",
                )

    colorbar = fig.colorbar(image, ax=ax, fraction=0.035, pad=0.025)
    colorbar.set_label("Risk")
    colorbar.outline.set_linewidth(0.6)

    return fig


def main():
    matrix = load_risk_matrix(YEAR)
    figure = plot_figure(matrix)
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    stem = OUTPUT_FOLDER / "附图3热力图"
    figure.savefig(stem.with_suffix(".png"), dpi=600, bbox_inches="tight")
    figure.savefig(stem.with_suffix(".pdf"), bbox_inches="tight")
    figure.savefig(stem.with_suffix(".svg"), bbox_inches="tight")
    matrix.to_excel(OUTPUT_FOLDER / "附图3数据.xlsx")
    plt.close(figure)
    print(f"Saved figure and source data to: {OUTPUT_FOLDER}")


if __name__ == "__main__":
    main()
