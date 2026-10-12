# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import os
import pandas as pd

# -------------------------------
# 参数设置
# -------------------------------
folder_path = 'data/processed/国家风险汇总标准化/'
summary_file = 'data/processed/贸易量风险合并结果-合并标准化.xlsx'
summary_sheet = 'Sheet1'
output_dir = 'data/processed/'

target_years = ['2000', '2009', '2023']
target_nodes = ['CHN', 'JPN', 'KOR', 'DEU', 'FRA']

# -------------------------------
# 指定HS码顺序列表
# -------------------------------
mineralHS_list = [2504, 2601, 2602, 2603, 2604, 2605, 2606, 2607, 2608, 2609,
                  2610, 2613, 2614, 2846, 8107, 8112, 261610, 280450, 250510, 280490, 283691]

# -------------------------------
# 读取 summary，筛选存在的 HS 并构造映射
# -------------------------------
summary_df = pd.read_excel(summary_file, sheet_name=summary_sheet)
existing_hs = summary_df['MineralHS'].dropna().unique().astype(int)
filtered_hs_list = [hs for hs in mineralHS_list if hs in existing_hs]

hs_to_mineral = (
    summary_df[summary_df['MineralHS'].isin(filtered_hs_list)]
    [['MineralHS', 'Mineral']]
    .drop_duplicates()
    .set_index('MineralHS')['Mineral']
    .to_dict()
)

# -------------------------------
# 初始化结果容器
# -------------------------------
results_sum = {country: [] for country in target_nodes}
results_mv = {country: [] for country in target_nodes}
results_mc = {country: [] for country in target_nodes}

# -------------------------------
# 遍历指定HS码
# -------------------------------
for hs_code in filtered_hs_list:
    matched_file = None
    for file_name in os.listdir(folder_path):
        if not file_name.endswith('.xlsx'):
            continue
        try:
            current_hs = int(file_name.split('_')[1])
            if current_hs == hs_code:
                matched_file = file_name
                break
        except:
            continue

    if not matched_file:
        print(f"未找到 HS 码 {hs_code} 对应的文件，跳过")
        continue

    mineral_name = hs_to_mineral.get(hs_code, f'HS{hs_code}')
    file_path = os.path.join(folder_path, matched_file)

    data_sum = {country: {'country': mineral_name} for country in target_nodes}
    data_mv = {country: {'country': mineral_name} for country in target_nodes}
    data_mc = {country: {'country': mineral_name} for country in target_nodes}

    for year in target_years:
        try:
            df = pd.read_excel(file_path, sheet_name=year)
        except Exception as e:
            print(f"读取失败 {matched_file} - {year}：{e}")
            continue

        if not {'node', 'MV', 'MC'}.issubset(df.columns):
            continue

        # df['sum'] = (df['MV'] + df['MC']) / 2
        df['sum'] = (df['IN'] + df['HHI']+ df['distance']+ df['com_outer']+ df['competition']+ df['Bilateral_pattern'])/6

        for country in target_nodes:
            val_mv = df.loc[df['node'] == country, 'MV']
            val_mc = df.loc[df['node'] == country, 'MC']
            val_sum = df.loc[df['node'] == country, 'sum']

            data_mv[country][f'{year}年'] = val_mv.values[0] if not val_mv.empty else 0
            data_mc[country][f'{year}年'] = val_mc.values[0] if not val_mc.empty else 0
            data_sum[country][f'{year}年'] = val_sum.values[0] if not val_sum.empty else 0

    for country in target_nodes:
        results_mv[country].append(data_mv[country])
        results_mc[country].append(data_mc[country])
        results_sum[country].append(data_sum[country])

# -------------------------------
# 写入结果 Excel 文件
# -------------------------------
def write_excel(results_dict, filename):
    output_file = os.path.join(output_dir, filename)
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        for country, data in results_dict.items():
            df_country = pd.DataFrame(data)
            df_country = df_country[['country', '2000年', '2009年', '2023年']]
            df_country.to_excel(writer, sheet_name=country, index=False)


write_excel(results_sum, '国家风险演变.xlsx')
write_excel(results_mv, '国家MV演变.xlsx')
write_excel(results_mc, '国家MC演变.xlsx')

print("✅ 已导出 3 个文件：MV+MC，MV，MC")
