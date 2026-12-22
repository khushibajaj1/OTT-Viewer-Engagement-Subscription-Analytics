"""
load_to_mysql.py
Loads the 7 final CSVs from data/processed/ into the MySQL database 'streamscope'.
Run sql/01_database_schema.sql in MySQL Workbench FIRST.
"""
import getpass

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

PROC = "data/processed/"
DB = "OTT_management"
# Parent tables first, children after (foreign keys need parents to exist)
TABLES = ["genres", "content", "content_genres", "viewers",
          "subscriptions", "viewing_activity", "ratings"]
DTYPES = {"content": {"duration_minutes": "Int64", "seasons": "Int64"}}

password = getpass.getpass("MySQL root password (typing is hidden): ")
url = URL.create("mysql+pymysql", username="root", password=password,
                 host="localhost", port=3306, database=DB,
                 query={"charset": "utf8mb4"})
engine = create_engine(url)

# Empty the tables first so the script can be re-run without duplicate keys
with engine.begin() as conn:
    conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
    for t in reversed(TABLES):
        conn.execute(text(f"TRUNCATE TABLE {t}"))
    conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))

csv_rows = {}
for t in TABLES:
    df = pd.read_csv(PROC + f"{t}.csv", dtype=DTYPES.get(t))
    csv_rows[t] = len(df)
    # Turn blanks (NaN) into None, which MySQL stores as NULL
    df = df.astype(object).where(df.notna(), None)
    df.to_sql(t, engine, if_exists="append", index=False,
              chunksize=2000, method="multi")
    print(f"Loaded {t}: {len(df)} rows")

# Verify: row count in MySQL must equal row count in the CSV
print("\nVERIFICATION")
all_ok = True
with engine.connect() as conn:
    for t in TABLES:
        n = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
        ok = n == csv_rows[t]
        all_ok = all_ok and ok
        print(f"[{'OK  ' if ok else 'FAIL'}] {t}: CSV {csv_rows[t]} | MySQL {n}")
print("\nALL TABLES MATCH." if all_ok else "\nMISMATCH FOUND - paste this output.")