"""Calculate ER for selected mineral-export disruption scenarios.

The ER definition, fixed denominators, network cleaning and industry mappings
follow the two original scenario scripts supplied by the author.
"""

from __future__ import annotations

import math
import os

import networkx as nx
import pandas as pd


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
icrg_file = r'data/raw/ICRG.xlsx'
distance_file = r'data/raw/country_capital_distances.txt'
base_dir = (
    r'data/processed/'
)
output_path = os.path.join(
    base_dir,
    '图5真实情景2.xlsx'
)


# ---------------------------------------------------------------------------
# Minerals and industries: unchanged from the original code
# ---------------------------------------------------------------------------
mineralHS_list = [
    2504, 2601, 2602, 2603, 2604, 2605, 2606, 2607, 2608, 2609,
    2610, 2613, 2614, 2846, 8107, 8112, 261610, 280450, 250510,
    280490, 283691,
]

solar = [
    8112, 280490, 261610, 280450, 2609, 8107, 2604, 250510,
    2608, 2606, 2603, 2601, 2607,
]
wind = [2610, 2605, 2613, 2846, 2602, 2608, 2606, 2603, 2601, 2607]
evs = [
    2504, 283691, 2614, 2846, 2602, 2604, 2605, 250510,
    2606, 2603, 2601, 2607,
]

IMPACT_THRESHOLD = 1e-9
FRAC = 1.0
DEFAULT_BASELINE_YEAR = 2023


scenarios = [
    {
        'name': '津巴布韦全面禁止21种矿产出口',
        'country': 'ZWE',
        'minerals': mineralHS_list,
        'add_aggregate': True,
    },
    {
        'name': '印度尼西亚镍矿出口完全中断（2019年基准）',
        'country': 'IDN',
        'minerals': [2604],
        'baseline_year': 2019,
        'add_aggregate': False,
    },
    {
        'name': '缅甸稀土化合物出口完全中断',
        'country': 'MMR',
        'minerals': [2846],
        'add_aggregate': False,
    },
    {
        'name': '刚果（金）铜矿及精矿出口完全中断',
        'country': 'ZAR',
        'minerals': [2603],
        'add_aggregate': False,
    },
    {
        'name': '巴拿马铜矿及精矿出口完全中断',
        'country': 'PAN',
        'minerals': [2603],
        'add_aggregate': False,
    },
]


def load_distance_graph(path):
    edges: list[tuple[str, str, float]] = []
    with open(path, 'r') as handle:
        for line in handle:
            source, target, distance = line.strip().split(",")
            edges.append((source, target, float(distance)))
    graph = nx.DiGraph()
    graph.add_weighted_edges_from(edges)
    return graph


def build_trade_graph(path):
    raw = pd.read_excel(path).rename(columns={"Quantity": "weight"})
    data = raw.drop(
        columns=[
            "ProductCode", "ReporterName", "PartnerName", "Year",
            "TradeFlowName",
        ],
        errors="ignore",
    )

    graph0 = nx.from_pandas_edgelist(
        data,
        "PartnerISO3",
        "ReporterISO3",
        ["weight"],
        create_using=nx.DiGraph(),
    )

    if "FRE" in graph0:
        graph0.remove_node("FRE")
    if "HKG" in graph0:
        graph0 = nx.relabel_nodes(graph0, {"HKG": "CHN"})
    if "MAC" in graph0:
        graph0 = nx.relabel_nodes(graph0, {"MAC": "CHN"})

    for source, target, attributes in list(graph0.edges(data=True)):
        if attributes["weight"] == 0 or source == target:
            graph0.remove_edge(source, target)

    # Preserve the original script's explicit merge step.
    graph = nx.DiGraph()
    for source, target, attributes in graph0.edges(data=True):
        weight = attributes["weight"]
        if graph.has_edge(source, target):
            weight += graph[source][target]["weight"]
        graph.add_edge(source, target, weight=weight)
    return graph


def compute_metrics(
    graph: nx.DiGraph,
    original_in: dict[str, float],
    original_out: dict[str, float],
    nodes: list[str],
    icrg: pd.DataFrame,
    distance_graph: nx.DiGraph,
    baseline_year: int = DEFAULT_BASELINE_YEAR,
) -> pd.DataFrame:
    in_metric: dict[str, float] = {}
    hhi_metric: dict[str, float] = {}
    distance_metric: dict[str, float] = {}

    icrg_iso = set(icrg["ISO3"].dropna())

    for node in nodes:
        total_in = original_in[node]

        in_value = 0.0
        for predecessor in graph.predecessors(node):
            weight = graph[predecessor][node]["weight"]
            if predecessor in icrg_iso:
                series = icrg.loc[icrg["ISO3"] == predecessor, baseline_year]
                icrg_value = float(series.iloc[0])
            else:
                icrg_value = 0.92375 * 100
            in_value += (weight / total_in) * (1 - icrg_value / 100)
        in_metric[node] = in_value

        hhi_metric[node] = sum(
            (graph[predecessor][node]["weight"] / total_in) ** 2
            for predecessor in graph.predecessors(node)
        )

        import_reliance = 0.0
        for predecessor in graph.predecessors(node):
            weight = graph[predecessor][node]["weight"]
            denominator = original_out.get(predecessor, 1)
            if distance_graph.has_edge(predecessor, node):
                distance = distance_graph[predecessor][node]["weight"]
            else:
                distance = 10.47889
            import_reliance += (weight / denominator) / distance

        distance_metric[node] = (
            1 - math.log(import_reliance) if import_reliance > 0 else 0.0
        )

    return pd.DataFrame(
        {
            "node": nodes,
            "IN": [in_metric[node] for node in nodes],
            "HHI": [hhi_metric[node] for node in nodes],
            "distance": [distance_metric[node] for node in nodes],
        }
    )


def relative_change(old: float, new: float) -> float:
    if old != 0:
        return abs(old - new) / old
    return 0.0 if new == 0 else 1.0


def compute_erl(baseline: pd.Series, shocked: pd.Series) -> float:
    return (
        relative_change(baseline["IN"], shocked["IN"])
        + relative_change(baseline["HHI"], shocked["HHI"])
        + relative_change(baseline["distance"], shocked["distance"])
    ) / 3


def simulate_one_mineral(
    scenario,
    mineral: int,
    icrg: pd.DataFrame,
    distance_graph: nx.DiGraph,
) -> dict:
    baseline_year = scenario.get("baseline_year", DEFAULT_BASELINE_YEAR)
    trade_file = os.path.join(base_dir, str(mineral), f'{baseline_year}.xlsx')
    if not os.path.exists(trade_file):
        raise FileNotFoundError(f"Missing mineral trade file: {trade_file}")

    graph = build_trade_graph(trade_file)
    outgoing_edges = list(graph.out_edges(scenario['country']))

    original_in = dict(graph.in_degree(weight="weight"))
    original_out = dict(graph.out_degree(weight="weight"))
    nodes = [node for node, degree in original_in.items() if degree > 0]

    if not nodes:
        return {
            "scenario": scenario['name'],
            "country": scenario['country'],
            "mineral": mineral,
            "percent": FRAC,
            "mineral_impact": 0.0,
            "total_nodes": 0,
            "n_impacted_countries": 0,
            "country_impacts": {},
        }

    baseline = compute_metrics(
        graph, original_in, original_out, nodes, icrg, distance_graph, baseline_year
    ).set_index("node")

    shocked_graph = graph.copy()
    shocked_graph.remove_edges_from(outgoing_edges)
    shocked = compute_metrics(
        shocked_graph, original_in, original_out, nodes, icrg, distance_graph, baseline_year
    ).set_index("node")

    country_impacts = {
        node: compute_erl(baseline.loc[node], shocked.loc[node]) for node in nodes
    }

    total_imports = sum(original_in[node] for node in nodes)
    import_weights = {
        node: original_in[node] / total_imports for node in nodes
    }
    mineral_impact = sum(
        import_weights[node] * country_impacts[node] for node in nodes
    )

    return {
        "scenario": scenario['name'],
        "country": scenario['country'],
        "mineral": mineral,
        "percent": FRAC,
        "mineral_impact": mineral_impact,
        "total_nodes": len(nodes),
        "n_impacted_countries": sum(
            value >= IMPACT_THRESHOLD for value in country_impacts.values()
        ),
        "country_impacts": country_impacts,
    }


def aggregate_scenario(scenario, rows):
    """Sum country and global ER across the scenario's minerals."""
    if not rows:
        raise ValueError(f"No mineral rows available for {scenario['name']}")

    target_countries = sorted(
        set().union(*(set(row["country_impacts"]) for row in rows))
    )
    country_impacts = {
        target: sum(
            row["country_impacts"].get(target, 0.0) for row in rows
        )
        for target in target_countries
    }

    return {
        "scenario": scenario['name'],
        "country": scenario['country'],
        "mineral": "ALL",
        "percent": FRAC,
        "mineral_impact": sum(row["mineral_impact"] for row in rows),
        "total_nodes": len(target_countries),
        "n_impacted_countries": sum(
            value >= IMPACT_THRESHOLD for value in country_impacts.values()
        ),
        "country_impacts": country_impacts,
    }


def to_wide_disruption_table(rows: list[dict]) -> pd.DataFrame:
    all_targets = sorted(
        set().union(*(set(row["country_impacts"]) for row in rows))
    )
    records: list[dict] = []
    for row in rows:
        record = {
            "scenario": row["scenario"],
            "country": row["country"],
            "mineral": row["mineral"],
            "percent": row["percent"],
            "mineral_impact": row["mineral_impact"],
            "total_nodes": row["total_nodes"],
            "n_impacted_countries": row["n_impacted_countries"],
        }
        record.update(
            {target: row["country_impacts"].get(target, 0.0) for target in all_targets}
        )
        records.append(record)
    return pd.DataFrame(records).fillna(0)


def sum_for_industry(rows: list[dict], mineral_set: set[int]) -> float:
    selected = [
        row["mineral_impact"]
        for row in rows
        if isinstance(row["mineral"], int) and row["mineral"] in mineral_set
    ]
    return sum(selected)


def build_industry_table(
    individual_rows: list[dict], aggregate_rows: list[dict]
) -> pd.DataFrame:
    records: list[dict] = []

    for row in individual_rows:
        mineral = row["mineral"]
        impact = row["mineral_impact"]
        records.append(
            {
                "scenario": row["scenario"],
                "country": row["country"],
                "mineral": mineral,
                "percent": row["percent"],
                "solar": impact if mineral in solar else 0.0,
                "wind": impact if mineral in wind else 0.0,
                "evs": impact if mineral in evs else 0.0,
            }
        )

    individual_by_scenario: dict[str, list[dict]] = {}
    for row in individual_rows:
        individual_by_scenario.setdefault(row["scenario"], []).append(row)

    for aggregate in aggregate_rows:
        components = individual_by_scenario[aggregate["scenario"]]
        records.append(
            {
                "scenario": aggregate["scenario"],
                "country": aggregate["country"],
                "mineral": "ALL",
                "percent": aggregate["percent"],
                "solar": sum_for_industry(components, set(solar)),
                "wind": sum_for_industry(components, set(wind)),
                "evs": sum_for_industry(components, set(evs)),
            }
        )

    return pd.DataFrame(records).fillna(0)


def main() -> None:
    icrg = pd.read_excel(icrg_file, sheet_name="2000-2020ICRG")
    distance_graph = load_distance_graph(distance_file)

    individual_rows: list[dict] = []
    aggregate_rows: list[dict] = []

    for scenario in scenarios:
        scenario_rows = [
            simulate_one_mineral(scenario, mineral, icrg, distance_graph)
            for mineral in scenario['minerals']
        ]
        individual_rows.extend(scenario_rows)
        if scenario['add_aggregate']:
            aggregate_rows.append(aggregate_scenario(scenario, scenario_rows))

    all_rows = individual_rows + aggregate_rows
    disruption_table = to_wide_disruption_table(all_rows)
    industry_table = build_industry_table(individual_rows, aggregate_rows)

    with pd.ExcelWriter(output_path) as writer:
        disruption_table.to_excel(
            writer, sheet_name="Disruption_Result", index=False
        )
        industry_table.to_excel(
            writer, sheet_name="Industry_Impact", index=False
        )

    print(f"Results exported to: {output_path}")
    print(f"Disruption_Result rows: {len(disruption_table)}")
    print(f"Industry_Impact rows: {len(industry_table)}")


if __name__ == "__main__":
    main()
