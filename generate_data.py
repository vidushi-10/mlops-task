"""One-off script to generate a deterministic sample data.csv (10,000 OHLCV rows)."""
import numpy as np
import pandas as pd

np.random.seed(42)
n = 10000

returns = np.random.normal(loc=0.0, scale=0.5, size=n)
close = 100 + np.cumsum(returns)
open_ = close - np.random.uniform(-0.5, 0.5, size=n)
high = np.maximum(open_, close) + np.random.uniform(0, 0.5, size=n)
low = np.minimum(open_, close) - np.random.uniform(0, 0.5, size=n)
volume = np.random.uniform(100, 1000, size=n)

df = pd.DataFrame({
    "open": open_,
    "high": high,
    "low": low,
    "close": close,
    "volume": volume,
})
df.to_csv("data.csv", index=False)
print(f"Wrote {len(df)} rows to data.csv")
