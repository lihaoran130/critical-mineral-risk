import os
import pandas as pd


def merge_mineral_risk_frames(mineral_frames):
    frames = []
    for mineral_hs, source in mineral_frames:
        data = source.copy().drop(columns=['RISK'], errors='ignore')
        if 'RISKnew' not in data.columns:
            raise ValueError(f"矿产{mineral_hs}缺少RISKnew列")
        data['MineralHS'] = mineral_hs
        frames.append(data)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)

# 文件夹路径
folder_path = 'data/processed/矿产风险合并标准化/'

# 获取文件夹下所有CSV文件
csv_files = [f for f in os.listdir(folder_path) if f.endswith('.csv')]

# 创建列表来存储各矿产数据
mineral_frames = []

# 遍历每个 CSV 文件并将其读取到 DataFrame 中
for file in csv_files:
    file_path = os.path.join(folder_path, file)
    df = pd.read_csv(file_path)
    new_filename = file.replace("_risk.csv", "")  # 去掉前后指定字符
    # 添加一列表示源文件名
    mineral_frames.append((new_filename, df))

# 合并所有矿产，并删除旧RISK列
merged_data = merge_mineral_risk_frames(mineral_frames)

# 将合并后的数据保存为新的 CSV 文件
merged_data.to_csv('data/processed/矿产风险汇总-合并标准化.csv', index=False)

print("CSV 文件合并完成，并添加源文件名列！")
