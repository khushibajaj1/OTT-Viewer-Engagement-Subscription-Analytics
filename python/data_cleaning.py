"""
data_cleaning.py
Loads all StreamScope tables, cleans them, validates every rule and
relationship, writes a quality report, and saves final CSVs to data/processed/.
NOTE: viewers, subscriptions, viewing_activity and ratings are SIMULATED data.
"""
import pandas as pd

PROC = "data/processed/"
SYN = "data/synthetic/"
REPORT_PATH = "reports/data_quality_report.txt"
START_DATE = pd.Timestamp("2025-01-01")
END_DATE = pd.Timestamp("2026-11-30")

PLAN_PRICE = {"Mobile": 3.99, "Basic": 7.99, "Standard": 12.99, "Premium": 17.99}
log = []
issues = 0


def say(text=""):
    """Print a line and remember it for the report file."""
    print(text)
    log.append(str(text))


def check(name, bad_count):
    """Record the result of one rule. bad_count = number of rows that break it."""
    global issues
    bad_count = int(bad_count)
    say(f"[{'OK  ' if bad_count == 0 else 'FAIL'}] {name}: {bad_count} problem rows")
    issues += bad_count


# ---------------------------------------------------------------
# 1. LOAD
# ---------------------------------------------------------------
say("STREAMSCOPE DATA QUALITY REPORT (viewer-side data is SIMULATED)")
say("=" * 60)
tables = {
    "content": pd.read_csv(PROC + "content.csv"),
    "genres": pd.read_csv(PROC + "genres.csv"),
    "content_genres": pd.read_csv(PROC + "content_genres.csv"),
    "viewers": pd.read_csv(SYN + "viewers.csv"),
    "subscriptions": pd.read_csv(SYN + "subscriptions.csv"),
    "viewing_activity": pd.read_csv(SYN + "viewing_activity.csv"),
    "ratings": pd.read_csv(SYN + "ratings.csv"),
}
say("\n1. ROW COUNTS")
for name, df in tables.items():
    say(f"   {name}: {len(df)} rows, {df.shape[1]} columns")

# ---------------------------------------------------------------
# 2. CLEAN: strip spaces, fix data types
# ---------------------------------------------------------------
for df in tables.values():
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()

say("\n2. DATE PARSING")
DATE_COLS = {
    "viewers": ["registration_date"],
    "subscriptions": ["subscription_start_date", "subscription_end_date"],
    "viewing_activity": ["watch_date"],
    "ratings": ["rating_date"],
}
for name, cols in DATE_COLS.items():
    for c in cols:
        blanks_before = tables[name][c].isna().sum()
        tables[name][c] = pd.to_datetime(tables[name][c], errors="coerce")
        check(f"{name}.{c} unparseable dates", tables[name][c].isna().sum() - blanks_before)

content = tables["content"]
content["duration_minutes"] = content["duration_minutes"].astype("Int64")
content["seasons"] = content["seasons"].astype("Int64")
genres, content_genres = tables["genres"], tables["content_genres"]
viewers, subs = tables["viewers"], tables["subscriptions"]
va, ratings = tables["viewing_activity"], tables["ratings"]

# ---------------------------------------------------------------
# 3. MISSING VALUES
# ---------------------------------------------------------------
say("\n3. MISSING VALUES")
EXPECTED_NULL = {("content", "duration_minutes"), ("content", "seasons"),
                 ("subscriptions", "subscription_end_date")}
for name, df in tables.items():
    for col, n in df.isna().sum().items():
        if n > 0:
            if (name, col) in EXPECTED_NULL:
                say(f"   {name}.{col}: {n} blanks (expected by design)")
            else:
                check(f"{name}.{col} unexpected blanks", n)

# ---------------------------------------------------------------
# 4. DUPLICATES
# ---------------------------------------------------------------
say("\n4. DUPLICATE KEYS")
PKS = {"content": ["content_id"], "genres": ["genre_id"],
       "content_genres": ["content_id", "genre_id"], "viewers": ["viewer_id"],
       "subscriptions": ["subscription_id"], "viewing_activity": ["viewing_id"],
       "ratings": ["rating_id"]}
for name, pk in PKS.items():
    check(f"{name} duplicate primary key {pk}", tables[name].duplicated(pk).sum())
check("ratings: same viewer rating same title twice",
      ratings.duplicated(["viewer_id", "content_id"]).sum())
check("exact duplicate rows in any table",
      sum(df.duplicated().sum() for df in tables.values()))

# ---------------------------------------------------------------
# 5. FOREIGN KEYS (every link must point to a real row)
# ---------------------------------------------------------------
say("\n5. FOREIGN KEYS")
check("content.genre_id -> genres", (~content["genre_id"].isin(genres["genre_id"])).sum())
check("content_genres.content_id -> content",
      (~content_genres["content_id"].isin(content["content_id"])).sum())
check("content_genres.genre_id -> genres",
      (~content_genres["genre_id"].isin(genres["genre_id"])).sum())
check("subscriptions.viewer_id -> viewers", (~subs["viewer_id"].isin(viewers["viewer_id"])).sum())
check("viewing_activity.viewer_id -> viewers", (~va["viewer_id"].isin(viewers["viewer_id"])).sum())
check("viewing_activity.content_id -> content", (~va["content_id"].isin(content["content_id"])).sum())
check("ratings.viewer_id -> viewers", (~ratings["viewer_id"].isin(viewers["viewer_id"])).sum())
check("ratings.content_id -> content", (~ratings["content_id"].isin(content["content_id"])).sum())

# ---------------------------------------------------------------
# 6. BUSINESS RULES
# ---------------------------------------------------------------
say("\n6. CONTENT RULES")
check("content_type not Movie/TV Show", (~content["content_type"].isin(["Movie", "TV Show"])).sum())
is_movie = content["content_type"] == "Movie"
check("movies without duration_minutes", (is_movie & content["duration_minutes"].isna()).sum())
check("TV shows without seasons", (~is_movie & content["seasons"].isna()).sum())
check("movies with seasons filled", (is_movie & content["seasons"].notna()).sum())
check("TV shows with duration_minutes filled", (~is_movie & content["duration_minutes"].notna()).sum())
check("release_year outside 1900-2026", (~content["release_year"].between(1900, 2026)).sum())

say("\n7. VIEWER AND SUBSCRIPTION RULES")
check("viewers: unknown age_group",
      (~viewers["age_group"].isin(["18-24", "25-34", "35-44", "45-54", "55+"])).sum())
check("viewers: registration outside simulated period",
      (~viewers["registration_date"].between(START_DATE, END_DATE)).sum())
check("subscriptions: unknown plan_type", (~subs["plan_type"].isin(PLAN_PRICE)).sum())
check("subscriptions: price does not match plan",
      (subs["monthly_price"].round(2) != subs["plan_type"].map(PLAN_PRICE)).sum())
check("subscriptions: unknown status",
      (~subs["subscription_status"].isin(["Active", "Cancelled", "Switched"])).sum())
ended = subs["subscription_end_date"].notna()
check("subscriptions: end date before start date",
      (ended & (subs["subscription_end_date"] < subs["subscription_start_date"])).sum())
check("subscriptions: end date after simulated period",
      (subs["subscription_end_date"] > END_DATE).sum())
check("subscriptions: Active but has an end date",
      ((subs["subscription_status"] == "Active") & ended).sum())
check("subscriptions: Cancelled/Switched but no end date",
      ((subs["subscription_status"] != "Active") & ~ended).sum())
check("viewers with more than one Active subscription",
      subs[subs["subscription_status"] == "Active"].duplicated("viewer_id").sum())
latest = (subs.sort_values(["viewer_id", "subscription_start_date"])
          .groupby("viewer_id")["plan_type"].last())
check("viewers.subscription_plan differs from latest subscription",
      (viewers["subscription_plan"].to_numpy()
       != latest.reindex(viewers["viewer_id"]).to_numpy()).sum())

say("\n8. VIEWING RULES")
check("watch duration <= 0", (va["watch_duration_minutes"] <= 0).sum())
check("watch duration > content duration",
      (va["watch_duration_minutes"] > va["content_duration_minutes"]).sum())
check("completion_percentage outside 0-100", (~va["completion_percentage"].between(0, 100)).sum())
recalc = (va["watch_duration_minutes"] / va["content_duration_minutes"] * 100).round(1)
check("completion_percentage does not match watch/content",
      ((recalc - va["completion_percentage"]).abs() > 0.11).sum())
check("watch_hour outside 0-23", (~va["watch_hour"].between(0, 23)).sum())
check("unknown device_type",
      (~va["device_type"].isin(["Smart TV", "Mobile", "Laptop", "Tablet"])).sum())
check("watch_date outside simulated period", (~va["watch_date"].between(START_DATE, END_DATE)).sum())

# Join each viewing record to the subscription that was active on that date.
s = subs[["viewer_id", "plan_type", "subscription_start_date", "subscription_end_date"]].copy()
s["sub_end"] = s["subscription_end_date"].fillna(END_DATE)
m = va[["viewing_id", "viewer_id", "watch_date", "device_type"]].merge(s, on="viewer_id")
m = m[(m["watch_date"] >= m["subscription_start_date"]) & (m["watch_date"] <= m["sub_end"])]
per_viewing = m.groupby("viewing_id").size()
check("viewing records outside any subscription period", len(va) - len(per_viewing))
check("viewing records matching MORE than one subscription (join inflation)", (per_viewing > 1).sum())
check("Mobile plan used on a Smart TV or Laptop",
      ((m["plan_type"] == "Mobile") & ~m["device_type"].isin(["Mobile", "Tablet"])).sum())

say("\n9. RATING RULES")
check("rating outside 1-5", (~ratings["rating"].between(1, 5)).sum())
check("rating_date outside simulated period", (~ratings["rating_date"].between(START_DATE, END_DATE)).sum())
good = va.loc[va["completion_percentage"] >= 50, ["viewer_id", "content_id"]].drop_duplicates()
key = pd.MultiIndex.from_frame(ratings[["viewer_id", "content_id"]])
check("ratings without a matching >=50% viewing",
      (~key.isin(pd.MultiIndex.from_frame(good))).sum())

# ---------------------------------------------------------------
# 10. OUTLIERS (reported, not removed)
# ---------------------------------------------------------------
say("\n10. OUTLIERS (IQR method; reported only)")
for col in ["watch_duration_minutes", "content_duration_minutes"]:
    q1, q3 = va[col].quantile([0.25, 0.75])
    upper = q3 + 1.5 * (q3 - q1)
    n_out = int((va[col] > upper).sum())
    say(f"   {col}: upper fence {upper:.1f} min, {n_out} rows above it "
        f"({n_out / len(va) * 100:.1f}%), max {va[col].max():.0f}. "
        "Kept: values are valid (long titles), not errors.")

# ---------------------------------------------------------------
# 11. SAVE
# ---------------------------------------------------------------
for name, cols in DATE_COLS.items():
    for c in cols:
        tables[name][c] = tables[name][c].dt.strftime("%Y-%m-%d")
for name, df in tables.items():
    df.to_csv(PROC + f"{name}.csv", index=False)

say("\n" + "=" * 60)
say(f"TOTAL DATA QUALITY ISSUES FOUND: {issues}")
say("Final files saved in data/processed/: " + ", ".join(f"{n}.csv" for n in tables))
with open(REPORT_PATH, "w", encoding="utf-8") as f:
    f.write("\n".join(log))
print(f"\nReport saved to {REPORT_PATH}")