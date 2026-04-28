"""筛选满足条件的行"""
import pandas as pd
df = pd.read_csv("data.csv")
filtered = df[df["age"] > 30]
print(filtered)
