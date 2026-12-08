import os
import pandas as pd


# ======================
# 1. 参数设置
# ======================
base_dir = (
    'data/processed'
)
output_file = os.path.join(base_dir, '2000-2023_贸易关系数和国家数.xlsx')

mineralHS_list = [
    2504, 2601, 2602, 2603, 2604, 2605, 2606, 2607, 2608, 2609,
    2610, 2613, 2614, 2846, 8107, 8112, 250510, 261610, 280450,
    280490, 283691
]
years = list(range(2000, 2024))


# ======================
# 2. 清洗单个贸易表
# ======================
def clean_trade_data(df):
    required_cols = ['PartnerISO3', 'ReporterISO3', 'Quantity']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f'缺少必要字段: {missing_cols}')

    data = df[required_cols].copy()
    data = data.rename(columns={
        'PartnerISO3': 'exporter',
        'ReporterISO3': 'importer',
        'Quantity': 'trade_volume'
    })

    data = data.dropna(subset=['exporter', 'importer', 'trade_volume'])
    data['exporter'] = data['exporter'].astype(str).str.upper().str.strip()
    data['importer'] = data['importer'].astype(str).str.upper().str.strip()
    data['trade_volume'] = pd.to_numeric(data['trade_volume'], errors='coerce')
    data = data.dropna(subset=['trade_volume'])
    data = data[data['trade_volume'] > 0].copy()

    # 与当前计算代码保持一致：港澳并入中国，剔除 FRE 和自贸易。
    replace_map = {'HKG': 'CHN', 'MAC': 'CHN'}
    data['exporter'] = data['exporter'].replace(replace_map)
    data['importer'] = data['importer'].replace(replace_map)
    data = data[(data['exporter'] != 'FRE') & (data['importer'] != 'FRE')]
    data = data[data['exporter'] != data['importer']]

    return (
        data[['exporter', 'importer']]
        .drop_duplicates()
        .sort_values(['exporter', 'importer'])
        .reset_index(drop=True)
    )


# ======================
# 3. 计算国家数和关系数
# ======================
def calculate_counts(relationships):
    unique_pairs = relationships[['exporter', 'importer']].drop_duplicates()
    exporters = set(unique_pairs['exporter'])
    importers = set(unique_pairs['importer'])

    return {
        '出口国数': len(exporters),
        '进口国数': len(importers),
        '国家总数': len(exporters | importers),
        '贸易关系数': len(unique_pairs)
    }


def _summary_by_group(all_relationships, group_col, output_col):
    rows = []
    for group_value, group_data in all_relationships.groupby(group_col, sort=True):
        row = {output_col: int(group_value)}
        row.update(calculate_counts(group_data))
        rows.append(row)
    return pd.DataFrame(rows)


# ======================
# 4. 遍历所有 HS 和年份
# ======================
def process_all_files(source_dir, hs_list, year_list):
    hs_year_rows = []
    relationship_list = []
    processed_files = 0
    skipped_files = 0

    for hs in hs_list:
        for year in year_list:
            file_path = os.path.join(source_dir, str(hs), f'{year}.xlsx')

            if not os.path.exists(file_path):
                print(f'文件不存在，跳过: {file_path}')
                skipped_files += 1
                continue

            try:
                df = pd.read_excel(file_path)
                relationships = clean_trade_data(df)
            except Exception as e:
                print(f'读取或清洗失败，跳过: {file_path}，错误: {e}')
                skipped_files += 1
                continue

            counts = calculate_counts(relationships)
            hs_year_rows.append({'mineral': hs, 'year': year, **counts})

            relationships = relationships.copy()
            relationships['mineral'] = hs
            relationships['year'] = year
            relationship_list.append(relationships)
            processed_files += 1
            print(f'已完成 HS={hs}, year={year}, 贸易关系数={counts["贸易关系数"]}')

    if not relationship_list:
        raise ValueError('没有读取到任何有效贸易关系，请检查数据路径和输入文件。')

    all_relationships = pd.concat(relationship_list, ignore_index=True)
    hs_year_result = pd.DataFrame(hs_year_rows).sort_values(
        ['mineral', 'year']
    ).reset_index(drop=True)
    year_result = _summary_by_group(all_relationships, 'year', 'year')
    hs_result = _summary_by_group(all_relationships, 'mineral', 'mineral')
    overall_result = pd.DataFrame([{
        '年份范围': f'{min(year_list)}-{max(year_list)}',
        'HS码数量': int(all_relationships['mineral'].nunique()),
        **calculate_counts(all_relationships)
    }])

    results = {
        'HS_年份统计': hs_year_result,
        '年度总体统计': year_result,
        'HS总体统计': hs_result,
        '全部总体统计': overall_result
    }
    return results, processed_files, skipped_files


# ======================
# 5. 检查并导出 Excel
# ======================
def export_results(results, output_path):
    for sheet_name, result in results.items():
        if result.empty:
            raise ValueError(f'{sheet_name} 没有可导出的统计结果')

        count_cols = ['出口国数', '进口国数', '国家总数', '贸易关系数']
        for col in count_cols:
            if col in result.columns:
                result[col] = result[col].astype(int)

        invalid = result[
            result['贸易关系数'] < result[['出口国数', '进口国数']].max(axis=1)
        ]
        if not invalid.empty:
            raise ValueError(f'{sheet_name} 的国家数与贸易关系数不一致')

    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        for sheet_name, result in results.items():
            result.to_excel(writer, sheet_name=sheet_name, index=False)


# ======================
# 6. 主程序
# ======================
def main():
    results, processed_files, skipped_files = process_all_files(
        base_dir, mineralHS_list, years
    )
    export_results(results, output_file)

    print()
    print('统计完成')
    print(f'成功处理文件数: {processed_files}')
    print(f'跳过文件数: {skipped_files}')
    print(f'输出文件: {output_file}')
    print()
    print('全部数据总体统计：')
    print(results['全部总体统计'].to_string(index=False))


if __name__ == '__main__':
    main()
