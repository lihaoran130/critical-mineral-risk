# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Supplementary Fig. 5 | Temporal evolution of trade risks for 21 critical minerals.

Only the panel order has been fixed as:
Si → Ga+ → Fe → Mo → Cr → Gr → Li → Mn → Te → Ti → Se → Cu →
Cd → Pb → RE → Sn → Co → Zn → Ni → Ag → Al
"""

import os
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

# =================== USER CONFIG ===================
DATA_PATH = r"data/processed/贸易量风险合并结果-合并标准化.xlsx"
SHEET = "Sheet1"
OUT_DIR = r"data/processed"
OUT_BASE = "图1附图矿产风险演变"

COLUMN_MAP = {
    "mineral": "MineralHS",
    "year": "year",
    "risk": "RISK",
    "name": "Mineral",
    "category": None,
}

MINERAL_CATEGORY_MAP = {
    # Increasing (16)
    "Si": "increasing",
    "Ga": "increasing",
    "Ga+": "increasing",
    "Fe": "increasing",
    "Mo": "increasing",
    "Cr": "increasing",
    "Gr": "increasing",
    "Li": "increasing",
    "Mn": "increasing",
    "Te": "increasing",
    "Ti": "increasing",
    "Se": "increasing",
    "Cu": "increasing",
    "Cd": "increasing",
    "Pb": "increasing",
    "RE": "increasing",
    "Sn": "increasing",

    # Fluctuating (4)
    "Ag": "fluctuating",
    "Ni": "fluctuating",
    "Zn": "fluctuating",
    "Co": "fluctuating",

    # Decreasing (1)
    "Al": "decreasing",
}

# Optional code -> display name
MINERAL_NAME_MAP = {}

# Fixed panel order, matching the reference figure exactly.
MINERAL_ORDER = [
    "Si",
    "Ga+",
    "Fe",
    "Mo",
    "Cr",
    "Gr",
    "Li",
    "Mn",
    "Te",
    "Ti",
    "Se",
    "Cu",
    "Cd",
    "Pb",
    "RE",
    "Sn",
    "Co",
    "Zn",
    "Ni",
    "Ag",
    "Al",
]

# Allows an existing Excel label "Ga" to be displayed and ordered as "Ga+".
# This changes only the displayed name, not the associated data.
MINERAL_NAME_ALIASES = {
    "Ga": "Ga+",
}

# --- Layout ---------------------------------------------------------------
NROWS, NCOLS = 7, 3
YEAR_TICKS = [2000, 2005, 2010, 2015, 2020, 2023]
FIGSIZE = (8.0, 10.0)

# --- Visual options -------------------------------------------------------
ANNOTATE_2023 = False
GROUP_BY_CATEGORY = True  # retained; fixed MINERAL_ORDER takes precedence

# --- Colour palette -------------------------------------------------------
CATEGORY_COLORS = {
    "increasing": "#F88F7A",
    "fluctuating": "#FFCF7F",
    "decreasing": "#A6D785",
}

CATEGORY_FILL = {
    "increasing": "#FDD2CB",
    "fluctuating": "#FFE9C2",
    "decreasing": "#D7ECC4",
}

CATEGORY_ORDER = ["increasing", "fluctuating", "decreasing"]
# ===================================================


# ---------- Nature-ish global style ----------
mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 7,
    "axes.linewidth": 0.6,
    "axes.edgecolor": "#333333",
    "axes.titlesize": 7.4,
    "axes.labelsize": 7,
    "xtick.labelsize": 6,
    "ytick.labelsize": 5.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.major.size": 2.5,
    "ytick.major.size": 2.0,
    "legend.fontsize": 7,
    "figure.dpi": 150,
    "savefig.dpi": 600,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "svg.fonttype": "none",
})


def main():
    m = COLUMN_MAP["mineral"]
    yc = COLUMN_MAP["year"]
    rc = COLUMN_MAP["risk"]
    name_col = COLUMN_MAP["name"]
    cat_col = COLUMN_MAP["category"]

    df = pd.read_excel(DATA_PATH, sheet_name=SHEET)

    # Mean RISK per (mineral, year), unchanged from the original script.
    g = df.groupby([m, yc])[rc].mean().reset_index()

    # Display-name resolver.
    if name_col and name_col in df.columns:
        name_lookup = (
            df.drop_duplicates(m)
            .set_index(m)[name_col]
            .to_dict()
        )
    else:
        name_lookup = {}

    def raw_disp(mid):
        """Resolve the original mineral display name."""
        if mid in name_lookup:
            return str(name_lookup[mid]).strip()
        if mid in MINERAL_NAME_MAP:
            return str(MINERAL_NAME_MAP[mid]).strip()
        return str(mid).strip()

    def disp(mid):
        """Return the required canonical display name."""
        original_name = raw_disp(mid)
        return MINERAL_NAME_ALIASES.get(original_name, original_name)

    # ---- Category resolution ----
    # Priority: explicit map > optional category column > fluctuating.
    categories = {}
    unmapped = []

    for mid in g[m].unique():
        nm = disp(mid)

        if nm in MINERAL_CATEGORY_MAP:
            categories[mid] = MINERAL_CATEGORY_MAP[nm].lower()
        elif raw_disp(mid) in MINERAL_CATEGORY_MAP:
            categories[mid] = MINERAL_CATEGORY_MAP[raw_disp(mid)].lower()
        elif cat_col and cat_col in df.columns:
            val = df.loc[df[m] == mid, cat_col].dropna()
            categories[mid] = (
                str(val.iloc[0]).strip().lower()
                if len(val)
                else "fluctuating"
            )
        else:
            categories[mid] = "fluctuating"
            unmapped.append(nm)

    if unmapped:
        print(
            "WARNING: these minerals were not in MINERAL_CATEGORY_MAP and "
            "were defaulted to 'fluctuating':"
        )
        for nm in unmapped:
            print("   ", nm)

    # ---- Fixed panel order ----
    # Match the required order using mineral display names, rather than
    # relying on the Excel row order, risk values, mineral IDs or sorting.
    ids = list(g[m].unique())

    ids_by_display_name = {}
    duplicate_names = []

    for mid in ids:
        nm = disp(mid)

        if nm in ids_by_display_name:
            duplicate_names.append(nm)
        else:
            ids_by_display_name[nm] = mid

    if duplicate_names:
        duplicate_text = ", ".join(sorted(set(duplicate_names)))
        raise ValueError(
            "Multiple mineral IDs resolve to the same display name: "
            f"{duplicate_text}"
        )

    missing_minerals = [
        nm for nm in MINERAL_ORDER
        if nm not in ids_by_display_name
    ]

    if missing_minerals:
        available = ", ".join(sorted(ids_by_display_name))
        missing = ", ".join(missing_minerals)
        raise ValueError(
            f"Minerals missing from the Excel data: {missing}\n"
            f"Available mineral names: {available}"
        )

    # This is the only order used by the plotting loop.
    order = [ids_by_display_name[nm] for nm in MINERAL_ORDER]

    # Each panel retains its own y-axis range.
    fig, axes = plt.subplots(
        NROWS,
        NCOLS,
        figsize=FIGSIZE,
        sharex=True,
        sharey=False,
    )
    axes = np.atleast_1d(axes).ravel()

    for ax, mid in zip(axes, order):
        sub = g[g[m] == mid].sort_values(yc)
        xs = sub[yc].values.astype(float)
        ys = sub[rc].values.astype(float)

        cat = categories.get(mid, "fluctuating")
        col = CATEGORY_COLORS.get(cat, "#999999")
        fc = CATEGORY_FILL.get(cat, "#DDDDDD")

        # Light horizontal guide lines.
        ax.set_axisbelow(True)
        ax.yaxis.grid(True, color="#EEEEEE", linewidth=0.45)
        ax.xaxis.grid(False)

        # Soft fill under the curve.
        ax.fill_between(
            xs,
            ys,
            np.nanmin(ys),
            color=fc,
            alpha=0.85,
            linewidth=0,
            zorder=1,
        )

        # Raw annual data.
        ax.plot(
            xs,
            ys,
            color=col,
            linewidth=1.3,
            alpha=0.98,
            solid_capstyle="round",
            zorder=3,
        )
        ax.scatter(
            xs,
            ys,
            s=7,
            color=col,
            edgecolors="white",
            linewidths=0.35,
            zorder=4,
        )

        # 2023 value.
        if ANNOTATE_2023:
            ax.annotate(
                f"{ys[-1]:.2f}",
                xy=(xs[-1], ys[-1]),
                xytext=(3, 2),
                textcoords="offset points",
                fontsize=5.4,
                color=col,
                ha="left",
                va="center",
                clip_on=False,
                zorder=5,
                fontweight="bold",
            )

        # Canonical mineral title.
        ax.set_title(
            disp(mid),
            fontsize=7.4,
            pad=2.5,
            color=col,
            fontweight="bold",
        )

        for s in ("top", "right"):
            ax.spines[s].set_visible(False)

        for s in ("left", "bottom"):
            ax.spines[s].set_linewidth(0.6)
            ax.spines[s].set_color("#333333")

        ax.set_xticks(YEAR_TICKS)
        ax.set_xlim(
            min(YEAR_TICKS) - 0.5,
            max(YEAR_TICKS) + 0.5,
        )

        # Per-panel y-limits with the original padding calculation.
        ymin = float(np.nanmin(ys))
        ymax = float(np.nanmax(ys))
        span = ymax - ymin if ymax > ymin else max(abs(ymax), 0.01)
        pad = 0.12 * span

        ax.set_ylim(ymin - pad, ymax + pad)
        ax.yaxis.set_major_locator(MaxNLocator(3))
        ax.tick_params(
            length=2.5,
            width=0.6,
            colors="#333333",
        )

    # Remove unused panels, if any.
    for ax in axes[len(order):]:
        fig.delaxes(ax)

    # Keep year-tick labels visible at the bottom of every column.
    n = len(order)

    for col_i in range(NCOLS):
        col_idxs = [
            i for i in range(n)
            if i % NCOLS == col_i
        ]

        if col_idxs:
            bottom = axes[max(col_idxs)]
            bottom.tick_params(axis="x", labelbottom=True)

            for lbl in bottom.get_xticklabels():
                lbl.set_visible(True)

    # Shared axis titles.
    fig.text(
        0.5,
        0.045,
        "Year",
        ha="center",
        va="center",
        fontsize=8,
    )
    fig.text(
        0.012,
        0.5,
        "Risk",
        ha="center",
        va="center",
        rotation="vertical",
        fontsize=8,
    )

    # Legend.
    legend_text = {
        "increasing": "Increasing",
        "fluctuating": "Fluctuating",
        "decreasing": "Decreasing",
    }

    handles = []
    labels = []

    for c in CATEGORY_ORDER:
        handles.append(
            Line2D(
                [0],
                [0],
                color=CATEGORY_COLORS[c],
                lw=1.8,
                marker="o",
                markersize=4.5,
                markerfacecolor=CATEGORY_COLORS[c],
                markeredgecolor="white",
                markeredgewidth=0.4,
            )
        )
        labels.append(legend_text[c])

    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=len(labels),
        frameon=False,
        bbox_to_anchor=(0.5, 0.995),
        handlelength=1.8,
        columnspacing=1.5,
        handletextpad=0.5,
    )

    fig.subplots_adjust(
        left=0.085,
        right=0.985,
        top=0.92,
        bottom=0.065,
        wspace=0.42,
        hspace=0.62,
    )

    os.makedirs(OUT_DIR, exist_ok=True)

    pdf = os.path.join(OUT_DIR, OUT_BASE + ".pdf")
    png = os.path.join(OUT_DIR, OUT_BASE + ".png")

    fig.savefig(pdf, bbox_inches="tight")
    fig.savefig(png, dpi=600, bbox_inches="tight")

    print("saved:", pdf)
    print("saved:", png)

    print("\nPanel order:")
    for panel_number, mid in enumerate(order, start=1):
        print(
            f"  {panel_number:>2}. "
            f"{disp(mid):<4} -> {categories[mid]}"
        )


if __name__ == "__main__":
    main()
