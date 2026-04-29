"""Merge two CSV files."""
import pandas as pd

df1 = pd.read_csv("data/users.csv")
df2 = pd.read_csv("data/orders.csv")
merged = pd.merge(df1, df2, on="user_id")
merged.to_csv("data/output.csv", index=False)
