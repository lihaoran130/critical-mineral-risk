# -*- coding: utf-8 -*-
"""
计算进口量排名前30与高风险国家前20%的交集，结果保存到xlsx
"""
import os
import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# ── 路径配置 ──────────────────────────────────────
base_input = 'data/processed/'
import_data_file = 'data/processed/年度_产业进口量_2000-2023_全国家.xlsx'
output_file = 'data/processed/进口量与风险排名交集_前20百分比.xlsx'

# ── 21种矿产风险配置 ──────────────────────────────
mineral_risk_folder = os.path.join(base_input, '国家风险汇总标准化')
all_mineral_hs = {
    8112, 280490, 261610, 280450, 2609, 8107, 2604, 250510, 2608,
    2606, 2603, 2601, 2607, 2610, 2605, 2613, 2846, 2602, 2504,
    283691, 2614,
}
risk_columns = [
    'IN', 'HHI', 'distance', 'com_outer', 'competition',
    'Bilateral_pattern',
]

# ── 参数设置 ──────────────────────────────────────
year = 2023
top_n_import = 20         # 进口量仍按排名前N选取
risk_top_percent = 0.20     # 高风险国家按前20%选取

# ── 样式定义 ──────────────────────────────────────
header_font = Font(bold=True, color='FFFFFF')
header_fill = PatternFill('solid', fgColor='4472C4')
center_align = Alignment(horizontal='center', vertical='center')
thin_border = Border(
    left=Side(style='thin'),
    right=Side(style='thin'),
    top=Side(style='thin'),
    bottom=Side(style='thin')
)


def style_header(ws, row_num, col_count):
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row_num, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border


def auto_width(ws):
    for column_cells in ws.columns:
        max_length = 0
        column = column_cells[0].column_letter
        for cell in column_cells:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        ws.column_dimensions[column].width = min(max_length + 2, 30)


def calculate_country_mineral_risk(source):
    """按六项指标的行均值计算单种矿产的国家风险。"""
    required = {'node', *risk_columns}
    missing = required.difference(source.columns)
    if missing:
        raise KeyError(f'矿产风险文件缺少字段: {sorted(missing)}')
    values = source[risk_columns].mean(axis=1)
    values.index = source['node'].astype(str).str.strip()
    return values


def calculate_mean_mineral_risk(per_mineral, countries, expected_count=21):
    """缺失国家—矿产组合按0计入，固定除以21。"""
    if len(per_mineral) != expected_count:
        raise ValueError(
            f'预期{expected_count}种矿产，实际{len(per_mineral)}种'
        )
    country_index = pd.Index(pd.Series(countries, dtype='string').str.strip())
    matrix = pd.DataFrame(index=country_index)
    for hs, values in per_mineral.items():
        matrix[str(hs)] = values.reindex(country_index, fill_value=0.0)
    return matrix.fillna(0.0).sum(axis=1) / expected_count


def load_mean_mineral_risk(data_folder, hs_set, countries, analysis_year):
    """读取21种矿产年度文件并计算各国家的矿产风险均值。"""
    if len(hs_set) != 21:
        raise ValueError(f'矿产集合应为21种，实际为{len(hs_set)}种')
    per_mineral = {}
    for hs in sorted(hs_set):
        path = os.path.join(data_folder, f'标准化_{hs}_output.xlsx')
        if not os.path.exists(path):
            raise FileNotFoundError(f'未找到矿产风险文件: {path}')
        source = pd.read_excel(path, sheet_name=str(analysis_year))
        per_mineral[hs] = calculate_country_mineral_risk(source)
    return calculate_mean_mineral_risk(per_mineral, countries)


# ══════════════════════════════════════════════════════════════
# 主程序
# ══════════════════════════════════════════════════════════════

# 1. 读取进口量数据
import_df = pd.read_excel(import_data_file, sheet_name=str(year))
import_df = import_df.set_index('country')

# 2. 计算进口量排名
import_ranked = import_df.sort_values('total', ascending=False)
import_ranked['import_rank'] = range(1, len(import_ranked) + 1)
top_import_countries = import_ranked.head(top_n_import).index.tolist()

# 3. 读取21种矿产风险并计算国家平均风险排名
risk_mat = pd.DataFrame(index=import_df.index.astype(str).str.strip())
risk_mat['avg_risk'] = load_mean_mineral_risk(
    mineral_risk_folder,
    all_mineral_hs,
    risk_mat.index,
    year,
)

# 4. 计算风险排名（按降序，高风险在前）
risk_ranked = risk_mat.sort_values('avg_risk', ascending=False)
risk_ranked['risk_rank'] = range(1, len(risk_ranked) + 1)

# ══════════════════════════════════════════════════════════════
# 关键修改：按前20%选取高风险国家
# ══════════════════════════════════════════════════════════════
total_countries = len(risk_ranked)
top_n_risk = int(np.ceil(total_countries * risk_top_percent))  # 向上取整
top_risk_countries = risk_ranked.head(top_n_risk).index.tolist()

print(f"\n总国家数: {total_countries}")
print(f"高风险前{risk_top_percent*100:.0f}%对应国家数: {top_n_risk}")

# 5. 计算交集
intersection = set(top_import_countries) & set(top_risk_countries)
intersection_list = list(intersection)

# ══════════════════════════════════════════════════════════════
# 创建Excel输出
# ══════════════════════════════════════════════════════════════

wb = Workbook()

# ── Sheet 1: 进口量排名前N ────────────────────────
ws1 = wb.active
ws1.title = f'进口量排名Top{top_n_import}'

headers1 = ['排名', '国家', 'Total进口量', 'Solar进口量', 'Wind进口量', 'EVs进口量']
ws1.append(headers1)
style_header(ws1, 1, len(headers1))

for i, country in enumerate(top_import_countries, 1):
    row = import_ranked.loc[country]
    ws1.append([i, country, row['total'], row['solar'], row['wind'], row['evs']])

for row in ws1.iter_rows(min_row=2, min_col=3, max_col=6):
    for cell in row:
        cell.number_format = '#,##0'
        cell.border = thin_border

auto_width(ws1)

# ── Sheet 2: 风险排名前20% ─────────────────────────
ws2 = wb.create_sheet(f'风险Top{int(risk_top_percent*100)}%')

headers2 = ['排名', '国家', '21种矿产平均风险']
ws2.append(headers2)
style_header(ws2, 1, len(headers2))

for i, country in enumerate(top_risk_countries, 1):
    row = risk_ranked.loc[country]
    ws2.append([i, country, row['avg_risk']])

for row in ws2.iter_rows(min_row=2, min_col=3, max_col=3):
    for cell in row:
        cell.number_format = '0.0000'
        cell.border = thin_border

auto_width(ws2)

# ── Sheet 3: 交集结果 ─────────────────────────────
ws3 = wb.create_sheet('交集结果')

headers3 = ['国家', '进口排名', '风险排名', 'Total进口量', '平均风险', 'Solar进口量', 'Wind进口量', 'EVs进口量']
ws3.append(headers3)
style_header(ws3, 1, len(headers3))

intersection_data = []
for country in intersection_list:
    import_rank = top_import_countries.index(country) + 1
    risk_rank = top_risk_countries.index(country) + 1
    total_import = import_ranked.loc[country, 'total']
    avg_risk = risk_ranked.loc[country, 'avg_risk']
    solar_import = import_ranked.loc[country, 'solar']
    wind_import = import_ranked.loc[country, 'wind']
    evs_import = import_ranked.loc[country, 'evs']
    intersection_data.append([country, import_rank, risk_rank, total_import, avg_risk,
                              solar_import, wind_import, evs_import])

intersection_data.sort(key=lambda x: x[1])

for row in intersection_data:
    ws3.append(row)

for row in ws3.iter_rows(min_row=2):
    for i, cell in enumerate(row):
        cell.border = thin_border
        if i == 4:
            cell.number_format = '0.0000'
        elif i >= 3:
            cell.number_format = '#,##0'

auto_width(ws3)

# ── Sheet 4: 汇总统计 ─────────────────────────────
ws4 = wb.create_sheet('汇总统计')

summary_data = [
    ['分析参数', ''],
    ['分析年份', year],
    ['进口量选取方式', f'排名前{top_n_import}名'],
    ['高风险选取方式', f'前{risk_top_percent*100:.0f}%（共{top_n_risk}个国家）'],
    [''],
    ['结果统计', ''],
    ['总国家数', total_countries],
    ['进口量Top国家数', top_n_import],
    [f'风险Top{int(risk_top_percent*100)}%国家数', top_n_risk],
    ['交集国家数', len(intersection_list)],
    [''],
    ['交集国家列表', ', '.join(sorted(intersection_list))],
]

for row in summary_data:
    ws4.append(row)

for row_idx in [1, 6]:
    cell = ws4.cell(row=row_idx, column=1)
    cell.font = Font(bold=True, size=12)

auto_width(ws4)

# ── 保存文件 ─────────────────────────────────────
wb.save(output_file)
print(f"\n结果已保存到: {output_file}")
print(f"交集国家数量: {len(intersection_list)}")
print(f"交集国家: {sorted(intersection_list)}")
