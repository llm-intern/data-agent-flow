"""读取CSV文件并查看前5行"""
import pandas as pd
df = pd.read_csv("data.csv")
print(df.head())
