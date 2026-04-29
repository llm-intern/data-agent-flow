"""Script with a clean function that should become a subflow."""
import pandas as pd

df = pd.read_csv("data/input.csv")


def clean(df):
    df = df.dropna()
    df = df[df["age"] > 18]
    return df


result = clean(df)
result.to_csv("data/output.csv", index=False)
