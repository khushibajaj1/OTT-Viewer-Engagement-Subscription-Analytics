"""
prepare_content.py
Turns the raw Netflix catalogue (REAL public data from Kaggle) into three
clean relational tables: content, genres, content_genres.

Output files go to data/processed/.
"""
import numpy as np
import pandas as pd

RAW_PATH = "data/raw/netflix_titles.csv"
OUT_DIR = "data/processed/"
SAMPLE_SIZE = 1200   # how many titles to keep
SEED = 42            # fixed seed -> same result every run

# ---------------------------------------------------------------
# 1. LOAD
# ---------------------------------------------------------------
df = pd.read_csv(RAW_PATH)
print("Raw rows:", len(df))

# Remove stray spaces from every text column
for col in df.select_dtypes(include="object").columns:
    df[col] = df[col].str.strip()

# ---------------------------------------------------------------
# 2. FIX BROKEN ROWS
# A few rows have the duration (e.g. "74 min") typed into the
# 'rating' column. Move it to 'duration' and blank the rating.
# ---------------------------------------------------------------
shifted = df["rating"].str.contains("min", na=False)
print("Rows with duration stored in the rating column:", shifted.sum())
df.loc[shifted, "duration"] = df.loc[shifted, "rating"]
df.loc[shifted, "rating"] = np.nan

# ---------------------------------------------------------------
# 3. CLEAN SIMPLE COLUMNS
# ---------------------------------------------------------------
df["maturity_rating"] = (
    df["rating"].fillna("Unknown").replace({"NR": "Not Rated", "UR": "Not Rated"})
)

def first_country(text):
    """'United States, India' -> 'United States'. Missing -> 'Unknown'."""
    if pd.isna(text):
        return "Unknown"
    for part in text.split(","):
        if part.strip():
            return part.strip()
    return "Unknown"

df["country"] = df["country"].apply(first_country)
df["content_type"] = df["type"]

# ---------------------------------------------------------------
# 4. SPLIT DURATION INTO TWO NUMERIC COLUMNS
# Movies: "90 min"    -> duration_minutes = 90
# TV:     "2 Seasons" -> seasons = 2
# ---------------------------------------------------------------
parts = df["duration"].str.extract(r"(\d+)\s*(\w+)")
number = pd.to_numeric(parts[0], errors="coerce")
unit = parts[1].fillna("")

df["duration_minutes"] = number.where(unit.eq("min"))
df["seasons"] = number.where(unit.str.startswith("Season"))

# A movie must have a duration, a TV show must have seasons
bad = ((df["content_type"] == "Movie") & df["duration_minutes"].isna()) | (
    (df["content_type"] == "TV Show") & df["seasons"].isna()
)
print("Rows dropped for missing duration/seasons:", bad.sum())
df = df[~bad].copy()

# ---------------------------------------------------------------
# 5. SAMPLE 1,200 TITLES (reproducible)
# ---------------------------------------------------------------
df = df.sample(n=SAMPLE_SIZE, random_state=SEED).sort_index().reset_index(drop=True)
df["content_id"] = df.index + 1   # new primary key: 1, 2, 3, ...

# ---------------------------------------------------------------
# 6. GENRES: standardise names, then split one-cell-many-genres
# ---------------------------------------------------------------
GENRE_MAP = {
    "International Movies": "International",
    "International TV Shows": "International",
    "Horror Movies": "Horror",
    "Romantic Movies": "Romance",
    "Romantic TV Shows": "Romance",
    "Docuseries": "Documentaries",
    "Crime TV Shows": "Crime",
    "Reality TV": "Reality",
    "Kids' TV": "Kids & Family",
    "Children & Family Movies": "Kids & Family",
    "Stand-Up Comedy": "Stand-Up & Talk Shows",
    "Stand-Up Comedy & Talk Shows": "Stand-Up & Talk Shows",
    "Movies": "Other",
    "TV Shows": "Other",
}

def clean_genre(name):
    name = name.strip()
    if name in GENRE_MAP:
        return GENRE_MAP[name]
    if name.startswith("TV "):
        name = name[3:]
    for suffix in (" TV Shows", " Movies"):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
    return name

def genre_list(text):
    """'Dramas, International Movies' -> ['Dramas', 'International']"""
    if pd.isna(text):
        return ["Other"]
    cleaned = [clean_genre(g) for g in text.split(",")]
    return list(dict.fromkeys(cleaned))   # remove repeats, keep order

df["genre_names"] = df["listed_in"].apply(genre_list)

def primary_genre(names):
    """First genre, but prefer something more specific than 'International'."""
    for g in names:
        if g != "International":
            return g
    return names[0]

df["primary_genre"] = df["genre_names"].apply(primary_genre)

# ---------------------------------------------------------------
# 7. BUILD THE THREE TABLES
# ---------------------------------------------------------------
all_genres = sorted({g for names in df["genre_names"] for g in names})
genres = pd.DataFrame({"genre_id": range(1, len(all_genres) + 1),
                       "genre_name": all_genres})
genre_lookup = dict(zip(genres["genre_name"], genres["genre_id"]))

df["genre_id"] = df["primary_genre"].map(genre_lookup)

content = df[[
    "content_id", "show_id", "title", "content_type", "genre_id",
    "release_year", "country", "maturity_rating", "duration_minutes", "seasons",
]].rename(columns={"show_id": "source_show_id"})
content["duration_minutes"] = content["duration_minutes"].astype("Int64")
content["seasons"] = content["seasons"].astype("Int64")

rows = []
for _, r in df.iterrows():
    for g in r["genre_names"]:
        rows.append({"content_id": r["content_id"],
                     "genre_id": genre_lookup[g],
                     "is_primary": int(g == r["primary_genre"])})
content_genres = pd.DataFrame(rows)

# ---------------------------------------------------------------
# 8. VALIDATE BEFORE SAVING
# ---------------------------------------------------------------
assert content["content_id"].is_unique, "content_id must be unique"
assert genres["genre_id"].is_unique, "genre_id must be unique"
assert content["genre_id"].isin(genres["genre_id"]).all(), "bad genre FK in content"
assert content_genres["content_id"].isin(content["content_id"]).all(), "bad content FK"
assert content_genres["genre_id"].isin(genres["genre_id"]).all(), "bad genre FK in bridge"
assert not content_genres.duplicated(["content_id", "genre_id"]).any(), "duplicate links"
assert content_genres.groupby("content_id")["is_primary"].sum().eq(1).all(), \
    "each title needs exactly one primary genre"
for col in ["title", "content_type", "country", "maturity_rating", "release_year"]:
    assert content[col].notna().all(), f"missing values in {col}"
print("\nAll validation checks passed.")

# ---------------------------------------------------------------
# 9. SAVE
# ---------------------------------------------------------------
content.to_csv(OUT_DIR + "content.csv", index=False)
genres.to_csv(OUT_DIR + "genres.csv", index=False)
content_genres.to_csv(OUT_DIR + "content_genres.csv", index=False)

# ---------------------------------------------------------------
# 10. SUMMARY
# ---------------------------------------------------------------
print("\ncontent:", content.shape, "| genres:", genres.shape,
      "| content_genres:", content_genres.shape)
print("\nContent type counts:")
print(content["content_type"].value_counts())
print("\nTop 5 countries:")
print(content["country"].value_counts().head(5))
print("\nPrimary genre counts (top 8):")
print(content["genre_id"].map(dict(zip(genres["genre_id"], genres["genre_name"])))
      .value_counts().head(8))
print("\nFirst 5 rows of content:")
print(content.head())