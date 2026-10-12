# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import os
import pandas as pd

# ------------------ 配置 ------------------
risk_excel_paths = {
    'solar': 'data/processed/solar_国家风险.xlsx',
    'wind': 'data/processed/wind_国家风险.xlsx',
    'evs': 'data/processed/evs_国家风险.xlsx'
}
data_folder = 'data/processed/国家风险汇总标准化/'
summary_file = 'data/processed/贸易量风险合并结果-合并标准化.xlsx'
output_folder = 'data/processed/'

solar_hs = [8112, 280490, 261610, 280450, 2609, 8107, 2604, 250510, 2608, 2606, 2603, 2601, 2607]
wind_hs  = [2610, 2605, 2613, 2846, 2602, 2608, 2606, 2603, 2601, 2607]
evs_hs   = [2504, 283691, 2614, 2846, 2602, 2604, 250510, 2606, 2603, 2601, 2607]

category_map = {
    'solar': solar_hs,
    'wind': wind_hs,
    'evs': evs_hs
}

years = list(range(2000, 2024))  # 2000–2023

# ------------------ 读取HS码 -> 矿产名称 ------------------
summary_df = pd.read_excel(summary_file, sheet_name='Sheet1')
hs_to_mineral = summary_df[['MineralHS', 'Mineral']].drop_duplicates().set_index('MineralHS')['Mineral'].to_dict()

# ------------------ 主循环：每个类别 ------------------
for category, hs_list in category_map.items():
    print(f"\n▶ 正在处理类别：{category}")
    df_risk = pd.read_excel(risk_excel_paths[category], index_col=0)
    df_risk.index.name = 'node'
    df_risk = df_risk.reset_index()

    print(df_risk)
    all_years_data = []

    for year in years:
        str_year = str(year)
        if str_year not in df_risk.columns:
            print(f"⚠ 跳过年份 {year}（在风险文件中不存在）")
            continue

        # 获取前5国家
        top5_countries = df_risk.sort_values(by=str_year, ascending=False)['node'].head(5).tolist()
        result_df = pd.DataFrame({'国家': top5_countries})
        result_df.set_index('国家', inplace=True)

        # 对每个矿产文件填充 sum=(MC+MV)/2
        for hs_code in hs_list:
            file_path = os.path.join(data_folder, f'标准化_{hs_code}_output.xlsx')
            if not os.path.exists(file_path):
                continue

            try:
                df_year = pd.read_excel(file_path, sheet_name=str_year)
            except Exception as e:
                print(f"❌ 读取失败：{file_path} 年份：{str_year}, 错误：{e}")
                continue

            if not {'node', 'MV', 'MC'}.issubset(df_year.columns):
                continue

            # df_year['sum'] = (df_year['MV'] + df_year['MC'])/2
            df_year['sum'] = (df_year['IN'] + df_year['HHI'] + df_year['distance'] + df_year['com_outer'] + df_year['competition'] + df_year[
                'Bilateral_pattern']) / 6

            mineral_name = hs_to_mineral.get(hs_code, f'HS{hs_code}')

            for country in top5_countries:
                val = df_year.loc[df_year['node'] == country, 'sum']
                value = val.values[0] if not val.empty else 0
                result_df.loc[country, mineral_name] = value

        # 添加当前类别内前三矿产及其数值与占比
        mineral_cols = [hs_to_mineral.get(hs, f'HS{hs}') for hs in hs_list]

        for idx, row in result_df.iterrows():
            mineral_values = row[mineral_cols].dropna()
            sorted_minerals = mineral_values.sort_values(ascending=False)
            total = mineral_values.sum()

            for i in range(3):
                mineral = sorted_minerals.index[i] if i < len(sorted_minerals) else None
                value = sorted_minerals.iloc[i] if i < len(sorted_minerals) else None
                ratio = value / total if total and value is not None else 0

                result_df.loc[idx, f'Top{i+1}矿产'] = mineral
                result_df.loc[idx, f'Top{i+1}数值'] = value
                result_df.loc[idx, f'Top{i+1}占比'] = ratio



        result_df.reset_index(inplace=True)
        result_df['年份'] = year
        all_years_data.append(result_df)

    # 合并所有年份
    combined_df = pd.concat(all_years_data, ignore_index=True)

    # 输出单个合并 Excel
    output_file = os.path.join(output_folder, f'{category}_top5国家矿产风险_2000-2023.xlsx')
    combined_df.to_excel(output_file, index=False)
    print(f"✅ 已导出：{output_file}")
