import sys
import pandas as pd
import numpy as np
import matplotlib
import seaborn as sns
import scipy

print("Python version:", sys.version.split()[0])
print("pandas:", pd.__version__)
print("numpy:", np.__version__)
print("matplotlib:", matplotlib.__version__)
print("seaborn:", sns.__version__)
print("scipy:", scipy.__version__)

# A DataFrame is a table: rows and columns, like an Excel sheet.
df = pd.DataFrame({
    "title": ["Show A", "Show B", "Movie C"],
    "content_type": ["TV Show", "TV Show", "Movie"],
    "rating": [8.1, 7.4, 6.9],
})
print("\nOur first DataFrame:")
print(df)
print("\nAverage rating:", df["rating"].mean().round(2))