"""Create compact, journal-ready Source Data for Figures 4 and 5."""

from functools import lru_cache
from pathlib import Path

import networkx as nx
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


BASE_PATH = Path(
    "data/processed"
)
OUTPUT_FILE = Path(__file__).resolve().parent / "Figure4_5_Source_Data.xlsx"

MINERAL_NAMES = {
    2504: "Gr", 2601: "Fe", 2602: "Mn", 2603: "Cu", 2604: "Ni",
    2605: "Co", 2606: "Al", 2607: "Pb", 2608: "Zn", 2609: "Sn",
    2610: "Cr", 2613: "Mo", 2614: "Ti", 2846: "RE", 8107: "Cd",
    8112: "Ga+", 261610: "Ag", 280450: "Te", 250510: "Si",
    280490: "Se", 283691: "Li",
}
ACTIVE_MINERALS = tuple(MINERAL_NAMES)

FIGURE_SOURCE_COLUMNS = [
    "Scenario",
    "Exporter",
    "Mineral",
    "Importer_Rank",
    "Importer",
    "Exporter_Trade_tonnes",
    "Global_Trade_tonnes",
    "Exporter_Share_of_Global_Trade",
    "Bilateral_Trade_tonnes",
    "Importer_Total_Imports_tonnes",
    "Exporter_Share_of_Importer_Imports",
]

FIGURE4_CMSD2 = (
    ("ZAR", 2605), ("ZAF", 2610), ("ZAF", 2602), ("CHL", 283691),
    ("PHL", 2604), ("AUS", 2601), ("USA", 8112), ("GIN", 2606),
    ("PER", 261610),
)
FIGURE4_CMSD1_EXPORTERS = ("MOZ", "ZAF", "PHL", "PER", "GIN")
FIGURE5_FOCAL = (("CHN", 2846), ("CHL", 283691), ("ZAR", 2605))


def prepare_export_graph(source):
    """Build the exporter-to-importer graph used by the replication scripts."""
    required = {"PartnerISO3", "ReporterISO3", "Quantity"}
    missing = required.difference(source.columns)
    if missing:
        raise ValueError(f"Trade data missing columns: {sorted(missing)}")
    data = source[["PartnerISO3", "ReporterISO3", "Quantity"]].copy()
    data.columns = ["exporter", "importer", "weight"]
    data = data.dropna(subset=["exporter", "importer", "weight"])
    data["weight"] = pd.to_numeric(data["weight"], errors="coerce")
    data = data[data["weight"].gt(0)]
    data = data[~data["exporter"].eq(data["importer"])]
    data = data[~data["exporter"].eq("FRE") & ~data["importer"].eq("FRE")]
    data["exporter"] = data["exporter"].replace({"HKG": "CHN", "MAC": "CHN"})
    data["importer"] = data["importer"].replace({"HKG": "CHN", "MAC": "CHN"})
    data = data.groupby(["exporter", "importer"], as_index=False)["weight"].sum()
    return nx.from_pandas_edgelist(
        data, "exporter", "importer", ["weight"], create_using=nx.DiGraph()
    )


def exporter_statistics(graph, exporter):
    exporter_volumes = {
        node: float(graph.out_degree(node, weight="weight"))
        for node in graph.nodes
        if graph.out_degree(node, weight="weight") > 0
    }
    export_volume = exporter_volumes.get(exporter, 0.0)
    global_export_volume = float(graph.size(weight="weight"))
    export_rank = (
        1 + sum(volume > export_volume for volume in exporter_volumes.values())
        if export_volume > 0 else None
    )
    return {
        "export_volume": export_volume,
        "outgoing_links": int(graph.out_degree(exporter)) if exporter in graph else 0,
        "global_export_volume": global_export_volume,
        "global_share": export_volume / global_export_volume if global_export_volume else 0.0,
        "export_rank": export_rank,
        "positive_exporter_count": len(exporter_volumes),
    }


@lru_cache(maxsize=None)
def load_mineral_graph(mineral, base_path_string=None):
    base_path = Path(base_path_string) if base_path_string else BASE_PATH
    path = base_path / str(int(mineral)) / "2023.xlsx"
    if not path.exists():
        raise FileNotFoundError(f"Annual trade file not found: {path}")
    return prepare_export_graph(pd.read_excel(path))


def mineral_export_profile(mineral, exporter, base_path=BASE_PATH):
    graph = load_mineral_graph(int(mineral), str(Path(base_path)))
    return exporter_statistics(graph, exporter)


def _source_rows(graph, scenario, exporter, mineral, importer_limit=5):
    stats = exporter_statistics(graph, exporter)
    base = {
        "Scenario": scenario,
        "Exporter": exporter,
        "Mineral": mineral,
        "Exporter_Trade_tonnes": stats["export_volume"] / 1000.0,
        "Global_Trade_tonnes": stats["global_export_volume"] / 1000.0,
        "Exporter_Share_of_Global_Trade": stats["global_share"],
    }
    outgoing = list(graph.out_edges(exporter, data="weight")) if exporter in graph else []
    outgoing = sorted(outgoing, key=lambda edge: (-float(edge[2]), str(edge[1])))
    if not outgoing:
        return [{
            **base, "Importer_Rank": pd.NA, "Importer": pd.NA,
            "Bilateral_Trade_tonnes": pd.NA,
            "Importer_Total_Imports_tonnes": pd.NA,
            "Exporter_Share_of_Importer_Imports": pd.NA,
        }]
    rows = []
    for rank, (_, importer, weight) in enumerate(outgoing[:importer_limit], 1):
        importer_total = float(graph.in_degree(importer, weight="weight"))
        rows.append({
            **base,
            "Importer_Rank": rank,
            "Importer": importer,
            "Bilateral_Trade_tonnes": float(weight) / 1000.0,
            "Importer_Total_Imports_tonnes": importer_total / 1000.0,
            "Exporter_Share_of_Importer_Imports": (
                float(weight) / importer_total if importer_total else 0.0
            ),
        })
    return rows


def build_source_tables(base_path=BASE_PATH):
    base_path = Path(base_path)
    graphs = {
        mineral: load_mineral_graph(mineral, str(base_path))
        for mineral in ACTIVE_MINERALS
        if (base_path / str(mineral) / "2023.xlsx").exists()
    }
    figure4_rows = []
    for exporter, mineral in FIGURE4_CMSD2:
        if mineral in graphs:
            figure4_rows.extend(_source_rows(
                graphs[mineral], "CMSD2", exporter, MINERAL_NAMES[mineral]
            ))
    for exporter in FIGURE4_CMSD1_EXPORTERS:
        for mineral, graph in graphs.items():
            if exporter in graph and graph.out_degree(exporter, weight="weight") > 0:
                figure4_rows.extend(_source_rows(
                    graph, "CMSD1", exporter, MINERAL_NAMES[mineral]
                ))

    figure5_rows = []
    for exporter, mineral in FIGURE5_FOCAL:
        if mineral in graphs:
            figure5_rows.extend(_source_rows(
                graphs[mineral], "Country-mineral", exporter, MINERAL_NAMES[mineral]
            ))
    for mineral, graph in graphs.items():
        if "IRN" in graph and graph.out_degree("IRN", weight="weight") > 0:
            figure5_rows.extend(_source_rows(
                graph, "Country-mineral", "IRN", MINERAL_NAMES[mineral]
            ))

    figure4 = pd.DataFrame(figure4_rows, columns=FIGURE_SOURCE_COLUMNS)
    figure5 = pd.DataFrame(figure5_rows, columns=FIGURE_SOURCE_COLUMNS)
    return figure4, figure5


def _notes():
    return pd.DataFrame([
        ("Purpose", "Underlying trade values used for Figures 4 and 5."),
        ("Year", "2023."),
        ("Direction", "PartnerISO3 is the exporter; ReporterISO3 is the importer."),
        ("Units", "Trade quantities are converted from kilograms to metric tonnes."),
        ("Exporter share", "Exporter trade divided by total observed global trade for the mineral."),
        ("Importer share", "Bilateral trade divided by the importer's total observed imports."),
        ("Cleaning", "Missing/non-positive flows and self-loops are removed; FRE is removed; HKG and MAC are combined with CHN; duplicate edges are summed."),
    ], columns=["Item", "Definition"])


def _format_workbook(writer):
    for worksheet in writer.book.worksheets:
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions
        for cell in worksheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E78")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        headers = {cell.value: cell.column for cell in worksheet[1]}
        for name, column in headers.items():
            if name and "Share" in str(name):
                for row in range(2, worksheet.max_row + 1):
                    worksheet.cell(row, column).number_format = "0.00%"
            if name and str(name).endswith("_tonnes"):
                for row in range(2, worksheet.max_row + 1):
                    worksheet.cell(row, column).number_format = "#,##0.000"
        for index, cells in enumerate(worksheet.columns, 1):
            width = min(70, max(12, max(len(str(cell.value or "")) for cell in cells) + 2))
            worksheet.column_dimensions[get_column_letter(index)].width = width
        if worksheet.title == "Notes":
            worksheet.column_dimensions["A"].width = 20
            worksheet.column_dimensions["B"].width = 95
            for row in range(2, worksheet.max_row + 1):
                worksheet.cell(row, 2).alignment = Alignment(wrap_text=True, vertical="top")


def write_source_workbook(figure4, figure5, output_file=OUTPUT_FILE):
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
        figure4.to_excel(writer, sheet_name="Figure 4", index=False)
        figure5.to_excel(writer, sheet_name="Figure 5", index=False)
        _notes().to_excel(writer, sheet_name="Notes", index=False)
        _format_workbook(writer)
    return output_file


def main():
    figure4, figure5 = build_source_tables()
    write_source_workbook(figure4, figure5)
    print(f"Saved: {OUTPUT_FILE}")
    print(f"Figure 4 rows: {len(figure4)}; Figure 5 rows: {len(figure5)}")


if __name__ == "__main__":
    main()

