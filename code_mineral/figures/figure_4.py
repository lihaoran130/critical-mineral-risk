# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
"""将情景1–4绘制为 Nature Communications 风格的 2×2 极坐标合图。

运行前只需检查 INPUT_DIR 和四个 Excel 文件名是否与本机一致。
输出：NC_四情景合图.svg / .pdf / .tiff
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

# ------------------------- 路径 -------------------------
INPUT_DIR = Path(r"data/processed")
RISK_MAP_FILE = INPUT_DIR / "贸易量风险合并结果-合并标准化.xlsx"
FILES = {
    "CMSD1": INPUT_DIR / "情景1_高风险国家_new_算数平均分母不变.xlsx",
    "CMSD2": INPUT_DIR / "情景2_完全中断new-算术平均分母不变.xlsx",
    "CMSD3": INPUT_DIR / "情景3_随机中断4算数平均分母不变.xlsx",
    "CMSD4": INPUT_DIR / "情景4_减少出口4_算数平均分母不变.xlsx",
}
OUT = Path(r"outputs/figures/图4分母不变算数平均-统一轴")

# 数值标签的径向偏移：增大后可减少与圆点、虚线和柱顶的遮挡
BAR_VALUE_OFFSET = 0.05
MEAN_VALUE_OFFSET = 0.1

# ------------------------- 固定映射 -------------------------
INDUSTRIES = ["solar", "wind", "evs"]
INDUSTRY_LABELS = {"solar": "Solar ER", "wind": "Wind ER", "evs": "EVs ER"}
INDUSTRY_COLORS = {"solar": "#F3B35E", "wind": "#83B7D1", "evs": "#9BCB78"}
SOLAR = [8112, 280490, 261610, 280450, 2609, 8107, 2604, 250510, 2608, 2606, 2603, 2601, 2607]
WIND = [2610, 2605, 2613, 2846, 2602, 2608, 2606, 2603, 2601, 2607]
EVS = [2504, 283691, 2614, 2846, 2602, 2604, 250510, 2606, 2603, 2601, 2607]
INDUSTRY_MAP = {}
for code in SOLAR:
    INDUSTRY_MAP.setdefault(code, set()).add("solar")
for code in WIND:
    INDUSTRY_MAP.setdefault(code, set()).add("wind")
for code in EVS:
    INDUSTRY_MAP.setdefault(code, set()).add("evs")

MINERAL_COLORS = {
    "Co": "#4E79A7", "Si": "#A0CBE8", "Gr": "#F28E2B", "Ga+": "#FFBE7D",
    "RE": "#59A14F", "Cr": "#8CD17D", "Li": "#E15759", "Sn": "#FF9D9A",
    "Al": "#B07AA1", "Ag": "#D4A6C8", "Ni": "#9C755F", "Te": "#C49C94",
    "Fe": "#D37295", "Mn": "#F1B6C2", "Ti": "#79706E", "Se": "#BAB0AC",
    "Cu": "#B6992D", "Mo": "#D4C36A", "Cd": "#76B7B2", "Zn": "#86BCB6",
    "Pb": "#5B5EA6",
}

# ===================== 各情景坐标范围 =====================
# 这里的 max_pct 是每一层 ER 柱子的最大影响值。
# 例如 max_pct=0.40，表示该层 0–40% 映射到完整的环带高度。
# 如果数据中最大值大于该值，代码会自动截断到环带边界，避免柱子超出范围。
# 请根据实际数据需要修改 CMSD1–CMSD4 的数值。
SCENARIO_MAX_PCT = {
    "CMSD1": 1.1,
    "CMSD2": 1.1,
    "CMSD3": 1.1,
    "CMSD4": 1.1,
}

# 影响国家数的统一最大范围：
# CMSD2、CMSD3、CMSD4 三个情景全部按照 CMSD2 的范围绘制，便于横向比较。
IMPACTED_COUNTRY_MAX = {
    "CMSD1": 140,
    "CMSD2": 140,
    "CMSD3": 140,
    "CMSD4": 140,
}

mpl.rcParams.update({
    "font.family": "Arial",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 7, "axes.unicode_minus": False, "svg.fonttype": "none",
    "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False,
})


def read_hs_names():
    if not RISK_MAP_FILE.exists():
        return {}
    d = pd.read_excel(RISK_MAP_FILE, sheet_name="Sheet1")
    return (d.drop_duplicates("MineralHS").set_index("MineralHS")["Mineral"].to_dict())


def expand_rows(df, percent):
    """情景2–4：筛选 percent 后展开到 industry 维度。"""
    df = df[(df["percent"] == percent) & (df["mineral_impact"] > 0)].copy()
    rows = []
    for _, r in df.iterrows():
        for ind in INDUSTRY_MAP.get(r["mineral"], ()):
            rows.append({"mineral": r["mineral"], "country": r["country"],
                         "industry": ind, "impact": r["mineral_impact"],
                         "n_impacted": r["n_impacted_countries"]})
    return pd.DataFrame(rows)


def build_panel_data(path, scenario, hs2name):
    df = pd.read_excel(path, sheet_name="Disruption_Result")
    # 情景1沿用原脚本：前30个国家，直接按产业聚合。
    if scenario == "CMSD1":
        first30 = df["country"].drop_duplicates().iloc[:30]
        records = []
        for country in first30:
            sub = df[df["country"] == country]
            row = {"country": country, "mineral": None, "n_impacted": 0}
            for ind, codes in [("solar", SOLAR), ("wind", WIND), ("evs", EVS)]:
                si = sub[sub["mineral"].isin(codes)]
                row[ind] = si["mineral_impact"].sum()
                row[f"{ind}_n"] = int((si[[c for c in df.columns if c not in
                    ["country", "mineral", "percent", "mineral_impact", "total_nodes", "n_impacted_countries"]]] > 1e-9).any(axis=0).sum()) if len(si) else 0
            records.append(row)
        out = pd.DataFrame(records)
        for _ in range(2):
            out = pd.concat([out, pd.DataFrame([{"country": "", "mineral": None,
                "solar": 0, "wind": 0, "evs": 0, "solar_n": 0, "wind_n": 0, "evs_n": 0}])], ignore_index=True)
        means = {i: out.iloc[:30][i].mean() for i in INDUSTRIES}
        return out, means, True

    percent = 1.0 if scenario == "CMSD2" else 0.5
    exp = expand_rows(df, percent)
    if exp.empty:
        raise ValueError(f"{scenario} 没有筛选到数据，请检查 percent 值。")
    piv = exp.pivot_table(index=["mineral", "country"], columns="industry",
                          values="impact", aggfunc="sum", fill_value=0).reset_index()
    for ind in INDUSTRIES:
        if ind not in piv:
            piv[ind] = 0.0
    piv["n_impacted"] = exp.groupby(["mineral", "country"])["n_impacted"].max().values
    piv = piv.sort_values(["mineral", "country"]).reset_index(drop=True)
    for _ in range(2):
        piv = pd.concat([piv, pd.DataFrame([{"mineral": None, "country": "", **{i: 0 for i in INDUSTRIES}, "n_impacted": 0}])], ignore_index=True)
    means = {i: exp.loc[exp.industry == i, "impact"].mean() for i in INDUSTRIES}
    return piv, means, False


def build_reference_segments(theta_w, n, simple):
    """
    生成灰色参考虚线和红色平均风险虚线共用的安全角度分段。

    - 所有情景均避开 0° 的国家影响数刻度轴；
    - CMSD1 额外跳过末尾两个空白国家扇区；
    - CMSD2–CMSD4 保留原有约 345° 处的空白区域。
    """
    tick_theta = 0.0
    axis_gap = 0.01                 # 0° 刻度轴两侧留白
    end_gap = 0.1                   # 圆周末端额外留白，沿用原分图处理方式

    safe_start = tick_theta + axis_gap
    safe_end = tick_theta + 2 * np.pi - axis_gap - end_gap

    # CMSD2–CMSD4：保留原脚本的 0°–345° 参考线范围，
    # 同时起点从 0° 改为 safe_start，避免穿过刻度轴。
    if not simple:
        original_end = 345 * np.pi / 180
        segment_end = min(original_end, safe_end)

        if segment_end > safe_start:
            return [np.linspace(safe_start, segment_end, 300)]
        return []

    # CMSD1：末尾两项是空白国家，参考线与均值线均不跨越该区域。
    blank_start = (n - 2) * theta_w - theta_w / 2
    blank_end = (n - 1) * theta_w + theta_w / 2

    segments = []

    # 从 0° 刻度轴右侧到第一个空白扇区之前
    if blank_start > safe_start:
        segments.append(np.linspace(safe_start, blank_start, 250))

    # 从第二个空白扇区之后到 0° 刻度轴左侧
    if blank_end < safe_end:
        segments.append(np.linspace(blank_end, safe_end, 120))

    return segments

def draw_impacted_country_scale(ax, inner, step, theta_w, max_n):
    """在 0°位置绘制每一环的影响国家数刻度，样式与原分图一致。"""
    tick_theta = 0
    for j in range(3):
        base, top = inner + j * step, inner + (j + 1) * step
        ax.plot([tick_theta, tick_theta], [base, top], color="black", lw=.8, zorder=20)
        ticks = np.linspace(base, top, 5)
        values = np.linspace(0, max_n, 5)
        for idx, (r, value) in enumerate(zip(ticks, values)):
            ax.plot([tick_theta - theta_w * .16, tick_theta], [r, r], color="black", lw=.7, zorder=20)
            if idx in (0, 2, 4):
                label_r = r - .014 if j == 0 else r + .014 if j == 2 else r
                ax.text(tick_theta - .038, label_r, f"{int(value)}", ha="right", va="center", fontsize=5.2, zorder=6)
        if j == 1:
            ax.text(tick_theta - .17, (base + top) / 2, "Number of Impacted Countries",
                    ha="center", va="center", rotation=90, fontsize=5.2, zorder=20)


def draw_panel(ax, data, means, scenario, hs2name, simple):
    n = len(data)
    theta_w = 2 * np.pi / n
    theta = np.arange(n) * theta_w + theta_w / 2
    bar_w, inner, outer = theta_w * .80, .30, 1.0
    step = (outer - inner) / 3
    max_pct = SCENARIO_MAX_PCT[scenario]

    max_n = (
        IMPACTED_COUNTRY_MAX["CMSD2"]
        if scenario in {"CMSD2", "CMSD3", "CMSD4"}
        else IMPACTED_COUNTRY_MAX["CMSD1"]
    )

    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    # 为上移后的红色平均风险数值预留顶部空间
    ax.set_ylim(0, 1.18)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["polar"].set_visible(False)

    segments = build_reference_segments(theta_w, n, simple)

    # 矿产背景扇区：最底层
    if not simple:
        for mineral, idx in data.groupby("mineral", dropna=True).groups.items():
            a0 = theta[min(idx)] - bar_w / 2
            a1 = theta[max(idx)] + bar_w / 2
            name = hs2name.get(mineral, str(mineral))
            col = MINERAL_COLORS.get(name, "#BDBDBD")

            ax.bar(
                a0, outer - inner, width=a1 - a0, bottom=inner,
                color=col, alpha=.14, edgecolor="none",
                align="edge", zorder=0
            )
            ax.text(
                (a0 + a1) / 2, inner - .055, name,
                ha="center", va="center", fontsize=5.5, zorder=1
            )

    # 1. 柱状图层
    for i, row in data.iterrows():
        if row.get("country", "") == "":
            continue

        for j, ind in enumerate(INDUSTRIES):
            base = inner + j * step
            value = float(row[ind])
            h = step * min(max(value / max_pct, 0.0), 1.0)

            ax.bar(
                theta[i], h, bottom=base, width=bar_w,
                color=INDUSTRY_COLORS[ind],
                edgecolor="white", lw=.35, zorder=3
            )

            if h > .001:
                ax.text(
                    theta[i], base + h + BAR_VALUE_OFFSET,
                    f"{row[ind] * 100:.2f}%",
                    ha="center", va="bottom", fontsize=4.7, zorder=7
                )

        ax.text(
            theta[i], 1.065, str(row["country"]),
            ha="center", va="center", fontsize=5.5, zorder=3
        )

    # 2. 灰色参考虚线层：覆盖柱状图
    for j in range(3):
        for r in (inner + j * step, inner + (j + 1) * step):
            for seg in segments:
                ax.plot(
                    seg, np.full_like(seg, r),
                    ls="--", lw=.45, color="#8A8A8A", zorder=4
                )

    # 保持原有国家影响数刻度
    draw_impacted_country_scale(ax, inner, step, theta_w, max_n)

    # 3. 国家影响值圆点层：覆盖灰色虚线
    for i, row in data.iterrows():
        if row.get("country", "") == "":
            continue

        for j, ind in enumerate(INDUSTRIES):
            base = inner + j * step
            val = row.get(f"{ind}_n", row.get("n_impacted", 0))

            if not simple and ind not in INDUSTRY_MAP.get(row.get("mineral"), ()):
                val = 0

            if val > 0:
                n_ratio = min(max(float(val) / max_n, 0.0), 1.0)
                ax.scatter(
                    theta[i], base + step * n_ratio,
                    s=12,
                    facecolor=INDUSTRY_COLORS[ind],
                    edgecolor="black",
                    lw=.55,
                    zorder=5
                )

    # 4. 红色平均风险虚线与数值：最上层
    for j, ind in enumerate(INDUSTRIES):
        mean_ratio = min(max(float(means[ind]) / max_pct, 0.0), 1.0)
        r = inner + j * step + step * mean_ratio

        for seg in segments:
            ax.plot(
                seg, np.full_like(seg, r),
                ls="--", color="#EE2B2B", lw=1.0, zorder=6
            )

        ax.text(
            np.pi, r + MEAN_VALUE_OFFSET,
            f"{means[ind] * 100:.2f}%",
            color="#EE2B2B", fontsize=6,
            ha="center", zorder=7
        )

    ax.text(
        0, 0, scenario,
        ha="center", va="center",
        fontsize=11, fontweight="bold", zorder=7
    )

def main():
    hs2name = read_hs_names()
    fig, axes = plt.subplots(2, 2, figsize=(10.8, 10.8), subplot_kw={"polar": True})
    for ax, (scenario, path) in zip(axes.flat, FILES.items()):
        data, means, simple = build_panel_data(path, scenario, hs2name)
        draw_panel(ax, data, means, scenario, hs2name, simple)
    for ax, label in zip(axes.flat, ["a", "b", "c", "d"]):
        ax.text(-.10, 1.07, label, transform=ax.transAxes, fontsize=12, fontweight="bold")
    # 共享主图例：行业 ER、平均 ER 与受影响国家数。
    main_handles = [Patch(facecolor=INDUSTRY_COLORS[i], label=INDUSTRY_LABELS[i]) for i in INDUSTRIES]
    main_handles += [Line2D([0], [0], color="#EE2B2B", ls="--", lw=1.0, label="Mean ER")]
    main_handles += [Line2D([0], [0], marker="o", color="black", markerfacecolor=INDUSTRY_COLORS[i], ls="None", ms=5.5, label=f"{i.capitalize()} Impacted Countries") for i in INDUSTRIES]
    main_legend = fig.legend(handles=main_handles, loc="lower center", bbox_to_anchor=(.5, .15), ncol=4,
                             frameon=False, fontsize=7, handlelength=1.8, columnspacing=1.25)

    # 最底部单独一行：矿产背景扇区颜色，不与主图例混排。
    mineral_handles = [Patch(facecolor=c, alpha=.25, edgecolor="none", label=m) for m, c in MINERAL_COLORS.items()]
    mineral_legend = fig.legend(handles=mineral_handles, loc="lower center", bbox_to_anchor=(.5, .12), ncol=len(MINERAL_COLORS),
                                frameon=False, fontsize=7, handlelength=1.35, columnspacing=.55, handletextpad=.28)
    fig.add_artist(main_legend)
    fig.subplots_adjust(left=.02, right=.98, top=.98, bottom=.19, wspace=.02, hspace=.02)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(OUT) + ".svg", bbox_inches="tight")
    fig.savefig(str(OUT) + ".pdf", bbox_inches="tight")
    fig.savefig(str(OUT) + ".tiff", dpi=600, bbox_inches="tight")
    plt.show()


if __name__ == "__main__":
    main()
