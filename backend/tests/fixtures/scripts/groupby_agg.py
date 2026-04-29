"""GroupBy aggregation script."""
import pandas as pd

df = pd.read_csv("data/sales.csv")
result = df.groupby("city")["salary"].agg("mean")
result.to_csv("data/output.csv")
