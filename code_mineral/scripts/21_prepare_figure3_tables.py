# -*- coding: utf-8 -*-
"""
整理16个国家 × 3个产业(solar/wind/evs) × 3个年份(2000/2010/2023)的
风险数据 + Top1/2/3矿产成分占比 + 2000→2023风险增速(%)，
汇总为一张符合 Nature Communications 风格的宽表 Excel。

本脚本直接复用原绘图代码中的数据读取与 compute_top3 计算逻辑，
不改变原始计算方法，只是把中间结果落盘为表格而非图形。

运行环境：需与原绘图脚本相同的本地路径 (base_input 等)。
"""

import os
import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

# ── 路径配置（与原脚本保持一致，按需修改）───────────────────
base_input    = 'data/processed/'
output_folder = 'data/processed/'
output_xlsx   = os.path.join(output_folder, "图3作图直接数据汇总.xlsx")

# ── 风险数据 & 配置（与原脚本一致）──────────────────────
risk_data_file = os.path.join(base_input, '贸易量风险合并结果-合并标准化.xlsx')
risk_data      = pd.read_excel(risk_data_file, sheet_name='Sheet1')
hs2name = (risk_data.drop_duplicates('MineralHS')[['MineralHS', 'Mineral']]
           .set_index('MineralHS')['Mineral'].to_dict())

industry_configs = {
    'solar': {'risk_file': 'solar_国家风险.xlsx',
              'hs_set': {8112, 280490, 261610, 280450, 2609, 8107, 2604, 250510, 2608, 2606, 2603, 2601, 2607}},
    'wind':  {'risk_file': 'wind_国家风险.xlsx',
              'hs_set': {261000, 2605, 2613, 2846, 2602, 2608, 2606, 2603, 2601, 2607}},
    'evs':   {'risk_file': 'evs_国家风险.xlsx',
              'hs_set': {2504, 283691, 2614, 2846, 2602, 2604, 2605,250510, 2606, 2603, 2601, 2607}},
}

top16 = ['DEU','NLD','CHN','KOR','JPN','MYS','IDN','IND','FRA','ESP','BEL','TUR','ARE','CAN','USA','GBR']

years = [2000, 2010, 2023]

# ── Top3 计算函数（与原脚本一致）────────────────────────
def compute_top3(hs_list, data_folder, hs2name, topN, year):
    per = {}
    for h in hs_list:
        fp = os.path.join(data_folder, f'标准化_{h}_output.xlsx')
        if not os.path.exists(fp):
            continue
        tmp = pd.read_excel(fp, sheet_name=str(year))
        cols = ['node', 'IN', 'HHI', 'distance', 'com_outer', 'competition', 'Bilateral_pattern']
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
        recs, columns=['Country', 'Top1', 'R1', 'Top2', 'R2', 'Top3', 'R3']
    ).set_index('Country')

# ── 读入各产业风险表（国家 x 年份）──────────────────────
risk_dfs = {}
for ind, cfg in industry_configs.items():
    df = pd.read_excel(os.path.join(base_input, cfg['risk_file']), sheet_name='Sheet1', index_col=0)
    df.index.name = 'country'
    df.columns = df.columns.map(str)
    risk_dfs[ind] = df

# ── 计算 Top3 矿产成分（每个产业 × 每个年份）────────────
composition = {
    ind: {
        yr: compute_top3(cfg['hs_set'], os.path.join(base_input, '国家风险汇总标准化'),
                          hs2name, top16, yr)
        for yr in years
    }
    for ind, cfg in industry_configs.items()
}

# ── 组装宽表 ─────────────────────────────────────────
records = []
for iso in top16:
    row = {'Country': iso}

    for ind in industry_configs:
        # 各年份风险值
        for yr in years:
            rv = np.nan
            if iso in risk_dfs[ind].index and str(yr) in risk_dfs[ind].columns:
                rv = risk_dfs[ind].at[iso, str(yr)]
            row[f'{ind}_Risk_{yr}'] = rv

        # 风险增速 (%)：2000 -> 2023
        r0 = row.get(f'{ind}_Risk_2000', np.nan)
        r1 = row.get(f'{ind}_Risk_2023', np.nan)
        if pd.notna(r0) and r0 != 0 and pd.notna(r1):
            row[f'{ind}_RiskGrowth_2000_2023_pct'] = (r1 - r0) / r0 * 100
        else:
            row[f'{ind}_RiskGrowth_2000_2023_pct'] = np.nan

        # 各年份 Top1/2/3矿产及占比
        for yr in years:
            comp = composition[ind][yr]
            if iso in comp.index:
                c = comp.loc[iso]
                for tcol, rcol in [('Top1', 'R1'), ('Top2', 'R2'), ('Top3', 'R3')]:
                    row[f'{ind}_{yr}_{tcol}_Mineral'] = c[tcol]
                    row[f'{ind}_{yr}_{tcol}_Share'] = c[rcol]
            else:
                for tcol in ['Top1', 'Top2', 'Top3']:
                    row[f'{ind}_{yr}_{tcol}_Mineral'] = np.nan
                    row[f'{ind}_{yr}_{tcol}_Share'] = np.nan

    records.append(row)

wide_df = pd.DataFrame(records)

# 列顺序：Country, 然后按 产业 -> (Risk, Growth, Top1..3 for each year) 分组排列
ordered_cols = ['Country']
for ind in industry_configs:
    for yr in years:
        ordered_cols.append(f'{ind}_Risk_{yr}')
    ordered_cols.append(f'{ind}_RiskGrowth_2000_2023_pct')
    for yr in years:
        for tcol in ['Top1', 'Top2', 'Top3']:
            ordered_cols.append(f'{ind}_{yr}_{tcol}_Mineral')
            ordered_cols.append(f'{ind}_{yr}_{tcol}_Share')

wide_df = wide_df[ordered_cols]

# ── 写出为带格式的 Excel（NC 风格：Times New Roman，清晰表头分组）──
wb = Workbook()
ws = wb.active
ws.title = "Summary"

font_name = "Times New Roman"
header_font = Font(name=font_name, size=10, bold=True, color="FFFFFF")
body_font = Font(name=font_name, size=10)
thin = Side(style='thin', color="B0B0B0")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

industry_fill = {
    'solar': PatternFill("solid", fgColor="F4B183"),
    'wind':  PatternFill("solid", fgColor="A9D18E"),
    'evs':   PatternFill("solid", fgColor="9DC3E6"),
}
country_fill = PatternFill("solid", fgColor="404040")

# 第一行：产业分组标题；第二行：具体列名
ws.cell(row=1, column=1, value="").font = header_font
ws.cell(row=1, column=1).fill = country_fill
ws.cell(row=2, column=1, value="Country").font = header_font
ws.cell(row=2, column=1).fill = country_fill
ws.cell(row=2, column=1).border = border

col_idx = 2
for ind in industry_configs:
    ind_cols = [c for c in ordered_cols if c.startswith(f'{ind}_')]
    start_col = col_idx
    for c in ind_cols:
        ws.cell(row=2, column=col_idx, value=c.replace(f'{ind}_', '')).font = header_font
        ws.cell(row=2, column=col_idx).fill = industry_fill[ind]
        ws.cell(row=2, column=col_idx).border = border
        ws.cell(row=2, column=col_idx).alignment = Alignment(horizontal='center', wrap_text=True)
        col_idx += 1
    end_col = col_idx - 1
    ws.merge_cells(start_row=1, start_column=start_col, end_row=1, end_column=end_col)
    top_cell = ws.cell(row=1, column=start_col, value=ind.upper())
    top_cell.font = header_font
    top_cell.fill = industry_fill[ind]
    top_cell.alignment = Alignment(horizontal='center')

# 写入数据
for r, row in enumerate(wide_df.itertuples(index=False), start=3):
    for c, val in enumerate(row, start=1):
        cell = ws.cell(row=r, column=c, value=(None if pd.isna(val) else val))
        cell.font = body_font
        cell.border = border
        if isinstance(val, float) and 'Share' in ordered_cols[c-1]:
            cell.number_format = '0.0%'
        elif isinstance(val, float) and 'Growth' in ordered_cols[c-1]:
            cell.number_format = '0.0"%"'
        elif isinstance(val, float):
            cell.number_format = '0.000'

# 列宽
ws.column_dimensions['A'].width = 10
for i in range(2, col_idx):
    ws.column_dimensions[get_column_letter(i)].width = 14

ws.freeze_panes = "B3"
ws.row_dimensions[1].height = 20
ws.row_dimensions[2].height = 30

# ── 数据说明 Sheet（NC 期刊风格要求方法学透明）───────────
ws2 = wb.create_sheet("Notes")
notes = [
    ["字段说明 (Column definitions)"],
    [""],
    ["{industry}_Risk_{year}", "该国在该产业、该年份的供应链风险原始值（来自 {industry}_国家风险.xlsx, Sheet1）"],
    ["{industry}_RiskGrowth_2000_2023_pct", "风险增速 = (Risk_2023 - Risk_2000) / Risk_2000 × 100%"],
    ["{industry}_{year}_Top1/2/3_Mineral", "该年份对该国风险贡献占比最高的前三种关键矿产名称"],
    ["{industry}_{year}_Top1/2/3_Share", "对应矿产在该国、该产业总风险构成中的占比（Top1+Top2+Top3 ≤ 100%）"],
    [""],
    ["矿产占比计算方法 (Methodology)"],
    ["对每个 HS 编码矿产，读取标准化_{HS}_output.xlsx 中对应年份 sheet，"
     "取 IN, HHI, distance, com_outer, competition, Bilateral_pattern 六个指标的均值作为该矿产对该国的风险贡献值；"
     "对同一国家跨矿产求和后归一化，取占比最高的前三种矿产及其占比。"],
    [""],
    ["数据来源 (Data sources)"],
    ["贸易量风险合并结果-合并标准化.xlsx（矿产 HS 编码-名称映射）"],
    ["solar/wind/evs_国家风险.xlsx（各产业国家风险原始值，2000-2023年度）"],
    ["国家风险汇总标准化/标准化_{HS}_output.xlsx（各矿产分年度网络指标）"],
    [""],
    ["国家样本 (Country sample, n=16)"],
    [", ".join(top16)],
]
for r, row in enumerate(notes, start=1):
    for c, val in enumerate(row, start=1):
        cell = ws2.cell(row=r, column=c, value=val)
        cell.font = Font(name=font_name, size=10, bold=(r in (1, 8, 11, 15)))
ws2.column_dimensions['A'].width = 100

wb.save(output_xlsx)
print(f"完成：已保存 -> {output_xlsx}")
print(f"共 {len(wide_df)} 个国家 × {len(ordered_cols)-1} 列指标")