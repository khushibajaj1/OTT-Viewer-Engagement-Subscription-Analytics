import pandas as pd

# 1. Load the CSV file into a DataFrame
df = pd.read_csv("data/raw/netflix_titles.csv")

# 2. Size of the table: (rows, columns)
print("Shape (rows, columns):", df.shape)

# 3. Column names
print("\nColumns:")
print(list(df.columns))

# 4. First 5 rows
print("\nFirst 5 rows:")
print(df.head())

# 5. Data types and non-null counts
print("\nInfo:")
df.info()

# 6. Missing values per column
print("\nMissing values per column:")
print(df.isnull().sum())

# 7. Duplicate rows
print("\nDuplicate rows:", df.duplicated().sum())

# 8. Movies vs TV Shows
print("\nContent type counts:")
print(df["type"].value_counts())

# 9. Top 10 countries by number of titles
print("\nTop 10 countries:")
print(df["country"].value_counts().head(10))