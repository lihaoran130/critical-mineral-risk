# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import pandas as pd
import os

# 设置文件夹路径
folder_path = 'data/processed/国家风险汇总标准化/'

# 获取文件夹中所有 Excel 文件
excel_files = [f for f in os.listdir(folder_path) if f.endswith('.xlsx')]

# 遍历每个文件
for file in excel_files:
    file_path = os.path.join(folder_path, file)

    # 读取 Excel 文件
    excel_data = pd.read_excel(file_path, sheet_name=None)  # sheet_name=None 会读取所有sheet

    # 创建一个空的 DataFrame 用于合并结果
    combined_result = pd.DataFrame()

    # 遍历每个 sheet
    for sheet_name, sheet_data in excel_data.items():
        # 检查需要的列是否存在
        required_columns = ['IN', 'HHI', 'distance', 'com_outer', 'competition', 'Bilateral_pattern', 'MC', 'MV',
                            'RISK']
        sheet_data['IN'] = sheet_data['IN'] * sheet_data['import']
        sheet_data['HHI'] = sheet_data['HHI'] * sheet_data['import']
        sheet_data['distance'] = sheet_data['distance'] * sheet_data['import']
        sheet_data['com_outer'] = sheet_data['com_outer'] * sheet_data['import']
        sheet_data['competition'] = sheet_data['competition'] * sheet_data['import']
        sheet_data['Bilateral_pattern'] = sheet_data['Bilateral_pattern'] * sheet_data['import']
        if all(col in sheet_data.columns for col in required_columns):
            # 计算指定列的和
            sum_values = sheet_data[required_columns].sum()

            # 将结果转换为 DataFrame 并添加 sheet 名
            result = sum_values.to_frame().T  # 转换为单行 DataFrame
            result['year'] = sheet_name  # 添加 sheet 名列

            # 合并到总结果中
            combined_result = pd.concat([combined_result, result], ignore_index=True)
        else:
            print(f"Warning: Sheet '{sheet_name}' does not contain all required columns.")


    # 生成新的文件名，去掉"标准化_"和"output"，并添加"risk"
    new_filename = file.replace("标准化_", "").replace("output.xlsx", "")  # 去掉前后指定字符
    new_filename = new_filename + "risk.csv"  # 在文件名末尾加上 "risk"

    # 输出为 CSV 文件，每个 Excel 文件对应一个 CSV 文件
    output_csv_path = os.path.join("data/processed/矿产风险合并标准化/", new_filename)
    combined_result.to_csv(output_csv_path, index=False)

    print(f"Processed {file}, results saved to {output_csv_path}")
