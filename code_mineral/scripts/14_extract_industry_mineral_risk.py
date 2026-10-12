# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import os
import pandas as pd

# ------------ 参数配置 ------------
csv_folder = 'data/processed/矿产风险合并标准化'  # ← 修改为你的 CSV 文件夹路径
summary_file = 'data/processed/贸易量风险合并结果-合并标准化.xlsx'
output_folder = 'data/processed/'  # ← 修改为输出位置

# 分类 HS 列表
solar_hs = [8112, 280490, 261610, 280450, 2609, 8107, 2604, 250510, 2608, 2606, 2603, 2601, 2607]
wind_hs  = [2610, 2605, 2613, 2846, 2602, 2608, 2606, 2603, 2601, 2607]
evs_hs   = [2504, 283691, 2614, 2846, 2602, 2604, 250510, 2606, 2603, 2601, 2607]

category_map = {
    'solar': solar_hs,
    'wind': wind_hs,
    'evs': evs_hs
}

# ------------ 读取 HS 对应矿产名 ------------
summary_df = pd.read_excel(summary_file, sheet_name='Sheet1')
hs_to_mineral = summary_df[['MineralHS', 'Mineral']].drop_duplicates().set_index('MineralHS')['Mineral'].to_dict()

# ------------ 主循环：每一类 ----------------
for category, hs_list in category_map.items():
    df_all = pd.DataFrame()

    for hs in hs_list:
        filename = f'{hs}_risk.csv'
        filepath = os.path.join(csv_folder, filename)
        if not os.path.exists(filepath):
            print(f'⚠ 文件不存在：{filepath}')
            continue

        try:
            df = pd.read_csv(filepath)
        except Exception as e:
            print(f'❌ 读取失败：{filepath}, 错误：{e}')
            continue

        if not {'year', 'MV', 'MC'}.issubset(df.columns):
            print(f'⚠ 文件格式不正确：{filepath}')
            continue

        df['sum'] = (df['MV'] + df['MC'])/2
        mineral_name = hs_to_mineral.get(hs, f'HS{hs}')
        df_clean = df[['year', 'sum']].copy()
        df_clean = df_clean.rename(columns={'sum': mineral_name})

        if df_all.empty:
            df_all = df_clean
        else:
            df_all = pd.merge(df_all, df_clean, on='year', how='outer')

    df_all = df_all.sort_values(by='year')
    output_path = os.path.join(output_folder, f'{category}_矿产风险.xlsx')
    df_all.to_excel(output_path, index=False)
    print(f'✅ 已导出：{output_path}')
