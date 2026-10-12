# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import pandas as pd
import os
import numpy as np
# 读取mergedcountry2.xlsx文件，获取最大值和最小值
mergedcountry = pd.read_excel('data/processed/mergedcountry.xlsx')

# 获取标准化所需的最大值和最小值
max_values = mergedcountry[['IN', 'HHI', 'distance', 'com_outer', 'competition', 'Bilateral_pattern']].max().round(10)
min_values = mergedcountry[['IN', 'HHI', 'distance', 'com_outer', 'competition', 'Bilateral_pattern']].min().round(10)
print(max_values)
print(min_values)

# 定义标准化函数
def normalize(column, min_value, max_value):
    return (column - min_value) / (max_value - min_value)


# 读取目标文件夹路径
folder_path = "data/processed/国家风险/"

# 获取文件夹中所有Excel文件
excel_files = [f for f in os.listdir(folder_path) if f.endswith('.xlsx')]

# 处理每个Excel文件
for file in excel_files:
    file_path = os.path.join(folder_path, file)
    print(file)
    # 为每个文件创建一个新的Excel文件
    output_file_path = os.path.join("data/processed/国家风险汇总标准化/", f"标准化_{file}")

    # 读取每个Excel文件中的所有sheet
    excel_data = pd.ExcelFile(file_path)

    with pd.ExcelWriter(output_file_path, engine='openpyxl') as writer:
        sheet_written = False
        # 处理每个sheet
        for sheet_name in excel_data.sheet_names:
            sheet_data = excel_data.parse(sheet_name)
            print(sheet_name)
            # 只处理包含必要列的sheet
            if all(col in sheet_data.columns for col in
                   ['IN', 'HHI', 'distance', 'com_outer', 'competition', 'Bilateral_pattern', 'import']):
                # 对['IN', 'HHI', 'distance', 'com_outer', 'competition', 'Bilateral_pattern']列进行标准化
                sheet_data['IN'] = normalize(sheet_data['IN'], min_values['IN'], max_values['IN'])
                sheet_data['HHI'] = normalize(sheet_data['HHI'], min_values['HHI'], max_values['HHI'])
                sheet_data['distance'] = normalize(sheet_data['distance'], min_values['distance'],
                                                   max_values['distance'])
                sheet_data['com_outer'] = normalize(sheet_data['com_outer'], min_values['com_outer'],
                                                    max_values['com_outer'])
                sheet_data['competition'] = normalize(sheet_data['competition'], min_values['competition'],
                                                      max_values['competition'])
                sheet_data['Bilateral_pattern'] = normalize(sheet_data['Bilateral_pattern'],
                                                            min_values['Bilateral_pattern'],
                                                            max_values['Bilateral_pattern'])

                # 计算MV列：每列分别乘以'import'列，再相加除以3
                sheet_data['MV'] = (sheet_data['IN'] * sheet_data['import'] +
                                    sheet_data['HHI'] * sheet_data['import'] +
                                    sheet_data['distance'] * sheet_data['import']) / 3

                # 计算MC列：每列分别乘以'import'列，再相加除以3
                sheet_data['MC'] = (sheet_data['com_outer'] * sheet_data['import'] +
                                    sheet_data['competition'] * sheet_data['import'] +
                                    sheet_data['Bilateral_pattern'] * sheet_data['import']) / 3
                sheet_data['RISK'] = np.sqrt(sheet_data['MC'] * sheet_data['MV'])
                # 将处理后的数据写入新文件的对应sheet
                sheet_data.to_excel(writer, sheet_name=sheet_name, index=False)
                # 标记有sheet被写入
                sheet_written = True
        # 如果没有写入任何sheet，跳过该文件的保存
        if not sheet_written:
            print(f"Warning: No valid sheet found in {file}. No data was written.")
            continue

print("处理完毕，所有数据已保存到对应的文件中。")
