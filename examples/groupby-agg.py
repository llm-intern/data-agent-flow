"""按列分组并计算统计量"""
import pandas as pd
df = pd.read_csv("data.csv")
result = df.groupby("department")["salary"].agg(["mean", "count", "sum"])
print(result)
