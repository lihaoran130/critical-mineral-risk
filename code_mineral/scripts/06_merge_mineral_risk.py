# Resolve all repository-relative data and output paths consistently.
from pathlib import Path as _RepositoryPath
import os as _repository_os
_REPOSITORY_ROOT = _RepositoryPath(__file__).resolve().parents[1]
_repository_os.chdir(_REPOSITORY_ROOT)
import os
import pandas as pd

# 文件夹路径
folder_path = 'data/processed/矿产风险合并标准化/'

# 获取文件夹下所有CSV文件
csv_files = [f for f in os.listdir(folder_path) if f.endswith('.csv')]

# 创建一个空的 DataFrame 来存储合并的数据
merged_data = pd.DataFrame()

# 遍历每个 CSV 文件并将其读取到 DataFrame 中
for file in csv_files:
    file_path = os.path.join(folder_path, file)
    df = pd.read_csv(file_path)
    new_filename = file.replace("_risk.csv", "")  # 去掉前后指定字符
    # 添加一列表示源文件名
    df['MineralHS'] = new_filename

    # 将当前 DataFrame 合并到总的 DataFrame 中
    merged_data = pd.concat([merged_data, df], ignore_index=True)

# 将合并后的数据保存为新的 CSV 文件
merged_data.to_csv('data/processed/矿产风险汇总-合并标准化.csv', index=False)

print("CSV 文件合并完成，并添加源文件名列！")
