"""合并两个DataFrame"""
import pandas as pd
df1 = pd.read_csv("employees.csv")
df2 = pd.read_csv("departments.csv")
merged = pd.merge(df1, df2, on="department_id")
print(merged)
