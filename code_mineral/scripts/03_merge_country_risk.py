# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import pandas as pd
import os

# 数据导入
# 文件路径
file_list = os.listdir('data/processed/国家风险/')
filenumber = len(file_list)
print(file_list)

# 初始化df_list和sheet_file_list
df_list = []

# 遍历每个文件和文件中的sheet
for file in file_list:
    xl = pd.ExcelFile('data/processed/国家风险/'+ file)
    for sheet_name in xl.sheet_names:
        df = xl.parse(sheet_name)
        # 为df添加file和sheet_name列
        df['file'] = file
        df['sheet_name'] = sheet_name
        df_list.append(df)

# 将所有数据合并
df_merged = pd.concat(df_list, ignore_index=True)

# 保存合并后的数据
df_merged.to_excel('data/processed/mergedcountry.xlsx', index=False)

# 输出合并后的数据（前几行）
print(df_merged.head())
