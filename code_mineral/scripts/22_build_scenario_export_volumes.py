"""Build the normalized 904-scenario supplementary-data workbook."""

from functools import lru_cache
from pathlib import Path

import numpy as np
import networkx as nx
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from figure4_5_trade_shares import BASE_PATH, MINERAL_NAMES, exporter_statistics


@lru_cache(maxsize=None)
def load_scenario_graph(mineral):
    """Reproduce the baseline network used by script 15."""
    source = pd.read_excel(BASE_PATH / str(mineral) / "2023.xlsx")
    graph = nx.from_pandas_edgelist(
        source.rename(columns={"Quantity": "weight"}),
        "PartnerISO3", "ReporterISO3", ["weight"], create_using=nx.DiGraph(),
    )
    if "FRE" in graph:
        graph.remove_node("FRE")
    for code in ("HKG", "MAC"):
        if code in graph:
            graph = nx.relabel_nodes(graph, {code: "CHN"})

    baseline = nx.DiGraph()
    for exporter, importer, weight in graph.edges(data="weight"):
        if weight != 0 and exporter != importer:
            baseline.add_edge(exporter, importer, weight=weight)
    return baseline


def mineral_export_profile(mineral, country):
    graph = load_scenario_graph(mineral)
    stats = exporter_statistics(graph, country)
    # Sum weighted out-degrees in the same order as script 15.
    out_volumes = dict(graph.out_degree(weight="weight"))
    total = sum(out_volumes.values())
    stats["global_export_volume"] = total
    stats["global_share"] = out_volumes.get(country, 0) / total if total else 0.0
    return stats


SCENARIO_FILES = {
    "CMSD1": BASE_PATH / "情景1_高风险国家_new_算数平均分母不变.xlsx",
    "CMSD2": BASE_PATH / "情景2_完全中断new-算术平均分母不变.xlsx",
    "CMSD3": BASE_PATH / "情景3_随机中断4算数平均分母不变.xlsx",
    "CMSD4": BASE_PATH / "情景4_减少出口4_算数平均分母不变.xlsx",
}
OUTPUT_FILE = BASE_PATH / "Supplementary_Data_904_Scenarios.xlsx"

MAIN_COLUMNS = [
    "Scenario_Number", "Scenario_Type", "Scenario_Code", "Exporter", "Minerals",
    "Disrupted_Volume_tonnes", "Interrupted_Trade_Links", "Disruption_Rate",
    "Export_Share", "Baseline_Export_Volume_tonnes", "Total_Export_Links",
    "Global_Trade_Volume_tonnes",
]
DETAIL_COLUMNS = [
    "Scenario_Number", "Exporter", "Mineral", "Export_Volume_tonnes",
    "Global_Trade_Volume_tonnes", "Export_Share", "Export_Volume_Rank",
    "Positive_Exporter_Count",
]
SCENARIO_LABELS = {
    "CMSD1": "Scenario 1", "CMSD2": "Scenario 2",
    "CMSD3": "Scenario 3", "CMSD4": "Scenario 4",
}
SHEET_NAMES = {
    "main": "Scenarios_1-904",
    "detail": "CMSD1_Mineral_Detail",
    "summary": "Scenario_Summary",
    "notes": "Notes",
}


def read_scenario_result(scenario):
    path = SCENARIO_FILES[scenario]
    if not path.exists():
        raise FileNotFoundError(f"Scenario result file not found: {path}")
    result = pd.read_excel(path, sheet_name="Disruption_Result")
    required = {"country", "mineral", "percent"}
    missing = required.difference(result.columns)
    if missing:
        raise ValueError(f"{path.name} missing columns: {sorted(missing)}")
    result = result.copy()
    result["country"] = result["country"].astype(str)
    result["mineral"] = result["mineral"].astype(int)
    result["percent"] = pd.to_numeric(result["percent"], errors="raise")
    return result


def make_single_mineral_record(
    scenario_number, scenario, country, mineral_name, disruption_rate,
    export_volume_kg, outgoing_links, global_trade_kg,
):
    if scenario == "CMSD2":
        disrupted_tonnes = export_volume_kg / 1000.0
        interrupted_links = outgoing_links
        export_share = export_volume_kg / global_trade_kg if global_trade_kg else 0.0
    elif scenario == "CMSD3":
        disrupted_tonnes = pd.NA
        interrupted_links = max(1, int(outgoing_links * disruption_rate)) if outgoing_links else 0
        export_share = export_volume_kg / global_trade_kg if global_trade_kg else 0.0
    elif scenario == "CMSD4":
        disrupted_kg = export_volume_kg * disruption_rate
        disrupted_tonnes = disrupted_kg / 1000.0
        interrupted_links = pd.NA
        export_share = disrupted_kg / global_trade_kg if global_trade_kg else 0.0
    else:
        raise ValueError(f"Unsupported scenario: {scenario}")
    return {
        "Scenario_Number": scenario_number,
        "Scenario_Type": SCENARIO_LABELS[scenario],
        "Scenario_Code": scenario,
        "Exporter": country,
        "Minerals": mineral_name,
        "Disrupted_Volume_tonnes": disrupted_tonnes,
        "Interrupted_Trade_Links": interrupted_links,
        "Disruption_Rate": disruption_rate,
        "Export_Share": export_share,
        "Baseline_Export_Volume_tonnes": export_volume_kg / 1000.0,
        "Total_Export_Links": outgoing_links,
        "Global_Trade_Volume_tonnes": global_trade_kg / 1000.0,
    }


def format_top_two_shares(details):
    if details.empty:
        return ""
    top = details.sort_values(["Export_Share", "Mineral"], ascending=[False, True]).head(2)
    return "; ".join(
        f"{row['Mineral']} {row['Export_Share']:.2%}" for _, row in top.iterrows()
    )


def build_cmsd1(start_number=1):
    source = read_scenario_result("CMSD1")
    main_records = []
    detail_records = []
    scenario_number = start_number
    for country in source["country"].drop_duplicates().iloc[:30]:
        subset = source[source["country"].eq(country)]
        country_details = []
        total_tonnes = 0.0
        total_links = 0
        minerals = []
        for mineral in subset["mineral"].drop_duplicates():
            stats = mineral_export_profile(int(mineral), country)
            if stats["export_volume"] <= 0:
                continue
            mineral_name = MINERAL_NAMES.get(int(mineral), str(int(mineral)))
            minerals.append(mineral_name)
            total_tonnes += stats["export_volume"] / 1000.0
            total_links += stats["outgoing_links"]
            detail = {
                "Scenario_Number": scenario_number,
                "Exporter": country,
                "Mineral": mineral_name,
                "Export_Volume_tonnes": stats["export_volume"] / 1000.0,
                "Global_Trade_Volume_tonnes": stats["global_export_volume"] / 1000.0,
                "Export_Share": stats["global_share"],
                "Export_Volume_Rank": stats["export_rank"],
                "Positive_Exporter_Count": stats["positive_exporter_count"],
            }
            country_details.append(detail)
            detail_records.append(detail)
        details = pd.DataFrame(country_details, columns=DETAIL_COLUMNS)
        main_records.append({
            "Scenario_Number": scenario_number,
            "Scenario_Type": "Scenario 1",
            "Scenario_Code": "CMSD1",
            "Exporter": country,
            "Minerals": ", ".join(minerals),
            "Disrupted_Volume_tonnes": total_tonnes,
            "Interrupted_Trade_Links": total_links,
            "Disruption_Rate": 1.0,
            "Export_Share": format_top_two_shares(details),
            "Baseline_Export_Volume_tonnes": total_tonnes,
            "Total_Export_Links": total_links,
            "Global_Trade_Volume_tonnes": pd.NA,
        })
        scenario_number += 1
    return main_records, detail_records


def build_single_mineral_scenarios(scenario, start_number):
    source = read_scenario_result(scenario).sort_values(
        ["mineral", "country", "percent"], kind="mergesort"
    )
    records = []
    for offset, row in enumerate(source.itertuples(index=False)):
        stats = mineral_export_profile(int(row.mineral), row.country)
        records.append(make_single_mineral_record(
            start_number + offset,
            scenario,
            row.country,
            MINERAL_NAMES.get(int(row.mineral), str(int(row.mineral))),
            float(row.percent),
            stats["export_volume"],
            stats["outgoing_links"],
            stats["global_export_volume"],
        ))
    return records


def build_all_scenarios():
    records, detail_records = build_cmsd1(1)
    next_number = len(records) + 1
    for scenario in ("CMSD2", "CMSD3", "CMSD4"):
        new_records = build_single_mineral_scenarios(scenario, next_number)
        records.extend(new_records)
        next_number += len(new_records)
    return (
        pd.DataFrame(records, columns=MAIN_COLUMNS),
        pd.DataFrame(detail_records, columns=DETAIL_COLUMNS),
    )


def numeric_allclose(left, right):
    """Compare numeric values after removing pandas object/nullable dtypes."""
    left_values = pd.to_numeric(left, errors="raise").to_numpy(dtype=float)
    right_values = pd.to_numeric(right, errors="raise").to_numpy(dtype=float)
    return bool(np.allclose(left_values, right_values))


def validate_output(main, detail):
    errors = []
    expected_counts = {"CMSD1": 30, "CMSD2": 46, "CMSD3": 414, "CMSD4": 414}
    if len(main) != 904 or main.groupby("Scenario_Code").size().to_dict() != expected_counts:
        errors.append(f"unexpected scenario counts: {main.groupby('Scenario_Code').size().to_dict()}")
    if main["Scenario_Number"].tolist() != list(range(1, 905)):
        errors.append("scenario numbers are not the consecutive integers 1-904")
    cmsd3 = main[main["Scenario_Code"].eq("CMSD3")]
    if not cmsd3["Disrupted_Volume_tonnes"].isna().all():
        errors.append("CMSD3 interrupted volume must be blank")
    cmsd4 = main[main["Scenario_Code"].eq("CMSD4")]
    if not cmsd4["Interrupted_Trade_Links"].isna().all():
        errors.append("CMSD4 interrupted links must be blank")
    if not numeric_allclose(
        cmsd4["Disrupted_Volume_tonnes"],
        cmsd4["Baseline_Export_Volume_tonnes"] * cmsd4["Disruption_Rate"],
    ):
        errors.append("CMSD4 interrupted volume formula mismatch")
    expected_share = (
        cmsd4["Disrupted_Volume_tonnes"] / cmsd4["Global_Trade_Volume_tonnes"]
    )
    if not numeric_allclose(cmsd4["Export_Share"], expected_share):
        errors.append("CMSD4 export share formula mismatch")
    cmsd2 = main[main["Scenario_Code"].eq("CMSD2")]
    if not cmsd2["Disruption_Rate"].eq(1.0).all():
        errors.append("CMSD2 disruption rate must equal 1")
    cmsd1 = main[main["Scenario_Code"].eq("CMSD1")].set_index("Scenario_Number")
    detail_totals = detail.groupby("Scenario_Number")["Export_Volume_tonnes"].sum()
    if not numeric_allclose(
        cmsd1["Disrupted_Volume_tonnes"],
        detail_totals.reindex(cmsd1.index, fill_value=0),
    ):
        errors.append("CMSD1 detail quantities do not reconcile")
    if errors:
        raise ValueError("; ".join(errors))


def _summary():
    return pd.DataFrame([
        ("Scenario 1", "CMSD1", 1, 30, 30, "Complete disruption of all relevant mineral exports from one supplier."),
        ("Scenario 2", "CMSD2", 31, 76, 46, "Complete disruption of one mineral export from one supplier."),
        ("Scenario 3", "CMSD3", 77, 490, 414, "Random disruption of 10%-90% of export links; disrupted volume is blank."),
        ("Scenario 4", "CMSD4", 491, 904, 414, "Proportional 10%-90% reduction across all export links for one supplier-mineral pair."),
    ], columns=["Scenario_Type", "Scenario_Code", "Start_Number", "End_Number", "Count", "Definition"])


def _notes():
    return pd.DataFrame([
        ("Data year", "Trade data are for 2023."),
        ("Trade direction", "PartnerISO3 is the exporter and ReporterISO3 is the importer."),
        ("Units", "Source Quantity is read in kilograms; output trade volumes are metric tonnes."),
        ("CMSD1 export share", "The main table reports the two minerals with the highest supplier shares in the Export_Share column. Full mineral shares and ranks are in CMSD1_Mineral_Detail."),
        ("CMSD3 disrupted volume", "The source results do not retain the randomly selected trade links, so disrupted volume is left blank rather than estimated."),
        ("CMSD4 export share", "Disrupted volume divided by observed global trade for the mineral, matching the values in parentheses in Supplementary Table 7."),
        ("Cleaning", "Matches script 15: build a DiGraph, remove FRE, relabel HKG then MAC as CHN, and remove zero-weight edges and self-loops. Duplicate directed edges follow DiGraph overwrite behavior."),
    ], columns=["Item", "Explanation"])


def _format_workbook(writer):
    fills = {"Scenario 1": "D9EAD3", "Scenario 2": "D0E0E3", "Scenario 3": "FFF2CC", "Scenario 4": "F4CCCC"}
    for worksheet in writer.book.worksheets:
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions
        for cell in worksheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E78")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        headers = {cell.value: cell.column for cell in worksheet[1]}
        for name in ("Disruption_Rate", "Export_Share"):
            column = headers.get(name)
            if column:
                for row in range(2, worksheet.max_row + 1):
                    value = worksheet.cell(row, column).value
                    if isinstance(value, (int, float)):
                        worksheet.cell(row, column).number_format = "0.00%"
        for name in (
            "Disrupted_Volume_tonnes", "Baseline_Export_Volume_tonnes",
            "Global_Trade_Volume_tonnes", "Export_Volume_tonnes",
        ):
            column = headers.get(name)
            if column:
                for row in range(2, worksheet.max_row + 1):
                    worksheet.cell(row, column).number_format = "#,##0.000"
        if worksheet.title == SHEET_NAMES["main"]:
            category_col = headers["Scenario_Type"]
            for row in range(2, worksheet.max_row + 1):
                color = fills.get(worksheet.cell(row, category_col).value)
                if color:
                    for cell in worksheet[row]:
                        cell.fill = PatternFill("solid", fgColor=color)
        for index, cells in enumerate(worksheet.columns, 1):
            width = min(85, max(11, max(len(str(cell.value or "")) for cell in cells) + 2))
            worksheet.column_dimensions[get_column_letter(index)].width = width
        for row in worksheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)


def write_output(main, detail, output_file=OUTPUT_FILE):
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
        main.to_excel(writer, sheet_name=SHEET_NAMES["main"], index=False)
        detail.to_excel(writer, sheet_name=SHEET_NAMES["detail"], index=False)
        _summary().to_excel(writer, sheet_name=SHEET_NAMES["summary"], index=False)
        _notes().to_excel(writer, sheet_name=SHEET_NAMES["notes"], index=False)
        _format_workbook(writer)
    return output_file


def main():
    main_table, detail = build_all_scenarios()
    validate_output(main_table, detail)
    write_output(main_table, detail)
    print(f"Saved: {OUTPUT_FILE}")
    print(f"Scenario counts: {main_table.groupby('Scenario_Code').size().to_dict()}")


if __name__ == "__main__":
    main()
