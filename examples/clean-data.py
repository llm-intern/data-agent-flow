"""数据清洗：处理缺失值和重复行"""
import pandas as pd
df = pd.read_csv("data.csv")
df = df.drop_duplicates()
df = df.fillna({"age": 0, "salary": df["salary"].mean()})
print(df.describe())
