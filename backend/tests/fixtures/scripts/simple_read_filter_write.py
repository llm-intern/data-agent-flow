"""Simple read-filter-write script for testing script-to-flow."""
import pandas as pd

df = pd.read_csv("data/input.csv")
filtered = df[df["age"] > 30]
filtered.to_csv("data/output.csv", index=False)
