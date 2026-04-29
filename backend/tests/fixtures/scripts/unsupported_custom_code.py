"""Script with unsupported/custom code patterns."""
import pandas as pd
import numpy as np

df = pd.read_csv("data/input.csv")

# Custom logic that can't be mapped to standard nodes
def custom_transform(df):
    for col in df.select_dtypes(include=[np.number]).columns:
        df[col] = df[col].apply(lambda x: np.log1p(x) if x > 0 else x)
    return df

result = custom_transform(df)
result.to_csv("data/output.csv", index=False)
