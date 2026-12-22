"""
data_generator.py
Generates SYNTHETIC (simulated) OTT data for the fictional platform StreamScope.
None of this is real viewing data. Titles come from the real public Netflix
catalogue (Kaggle); everything about viewers, viewing, subscriptions and
ratings is simulated. Fixed seed -> identical output on every run.
"""
import numpy as np
import pandas as pd

SEED = 42
N_VIEWERS = 2500
START_DATE = pd.Timestamp("2025-01-01")
END_DATE = pd.Timestamp("2026-11-30")
IN_DIR = "data/processed/"
OUT_DIR = "data/synthetic/"

rng = np.random.default_rng(SEED)   # the one random-number generator we use everywhere

# ---------------------------------------------------------------
# 1. LOAD THE REAL CATALOGUE
# ---------------------------------------------------------------
content = pd.read_csv(IN_DIR + "content.csv")
genres = pd.read_csv(IN_DIR + "genres.csv")
n_content = len(content)
assert (content["content_id"].to_numpy() == np.arange(1, n_content + 1)).all()

is_tv = (content["content_type"] == "TV Show").to_numpy()
genre_arr = content["genre_id"].to_numpy()
country_arr = content["country"].to_numpy()

# ASSUMPTION: the catalogue has no TV episode length, so we assume one per show.
episode_minutes = rng.choice([25, 30, 40, 45, 50, 60], size=n_content,
                             p=[0.15, 0.20, 0.10, 0.25, 0.15, 0.15])
content_minutes = np.where(is_tv, episode_minutes, content["duration_minutes"].to_numpy())
assert not np.isnan(content_minutes).any(), "every title needs a duration"
content_minutes = content_minutes.astype(int)

# ---------------------------------------------------------------
# 2. HOW POPULAR AND HOW GOOD IS EACH TITLE? (hidden, drives behaviour)
# ---------------------------------------------------------------
genre_ids = genres["genre_id"].to_numpy()
genre_pop_arr = rng.lognormal(0, 0.6, size=len(genre_ids))      # some genres are bigger
genre_pop = dict(zip(genre_ids, genre_pop_arr))
quality = np.clip(rng.normal(3.6, 0.5, n_content), 2.0, 4.8)    # true quality, 2-4.8
recency = np.select([content["release_year"].to_numpy() >= 2018,
                     content["release_year"].to_numpy() >= 2010],
                    [1.5, 1.0], default=0.6)                     # newer = a bit more popular
popularity = (rng.lognormal(0, 0.9, n_content)                   # a few hits, many modest titles
              * content["genre_id"].map(genre_pop).to_numpy()
              * recency
              * np.exp(0.4 * (quality - 3.6)))                   # better titles get watched more

# ---------------------------------------------------------------
# 3. VIEWERS (profile is hidden and NOT saved)
# ---------------------------------------------------------------
AGE_GROUPS = ["18-24", "25-34", "35-44", "45-54", "55+"]
age = rng.choice(AGE_GROUPS, size=N_VIEWERS, p=[0.22, 0.33, 0.22, 0.14, 0.09])

COUNTRIES = ["India", "United States", "United Kingdom", "Canada", "Brazil",
             "Germany", "Japan", "Australia", "France", "Mexico"]
COUNTRY_P = [0.30, 0.25, 0.09, 0.06, 0.06, 0.05, 0.05, 0.04, 0.05, 0.05]
viewer_country = rng.choice(COUNTRIES, size=N_VIEWERS, p=COUNTRY_P)

span = (END_DATE - START_DATE).days - 14
reg_offset = (rng.beta(1.2, 1.0, N_VIEWERS) * span).astype(int)   # more sign-ups later
reg_dates = START_DATE + pd.to_timedelta(reg_offset, unit="D")

PROFILES = ["casual", "regular", "binge"]
PROFILE_P = {"18-24": [0.35, 0.40, 0.25], "25-34": [0.40, 0.40, 0.20],
             "35-44": [0.48, 0.38, 0.14], "45-54": [0.55, 0.34, 0.11],
             "55+":   [0.62, 0.30, 0.08]}
profiles = np.array([rng.choice(PROFILES, p=PROFILE_P[a]) for a in age])

# ---------------------------------------------------------------
# 4. SUBSCRIPTIONS
# ---------------------------------------------------------------
PLANS = ["Mobile", "Basic", "Standard", "Premium"]
PLAN_P = [0.20, 0.30, 0.32, 0.18]
PLAN_PRICE = {"Mobile": 3.99, "Basic": 7.99, "Standard": 12.99, "Premium": 17.99}
MONTHLY_CHURN = {"casual": 0.08, "regular": 0.035, "binge": 0.015}

sub_rows = []
vinfo = []          # per-viewer facts reused when generating viewing
sub_id = 1
for i in range(N_VIEWERS):
    vid = i + 1
    start = reg_dates[i]
    plan1 = str(rng.choice(PLANS, p=PLAN_P))
    p = min(MONTHLY_CHURN[profiles[i]] * (1.3 if plan1 == "Mobile" else 1.0), 0.9)
    tenure_days = max(14, (int(rng.geometric(p)) - 1) * 30 + int(rng.integers(0, 30)))
    end = start + pd.Timedelta(days=tenure_days)
    final_end = end if end <= END_DATE else pd.NaT       # NaT = still subscribed
    span_end = final_end if pd.notna(final_end) else END_DATE
    span_days = (span_end - start).days

    plan2, switch_date = None, None
    if span_days >= 90 and rng.random() < 0.12:           # about 12% switch plan once
        switch_date = start + pd.Timedelta(days=int(rng.integers(30, span_days - 30)))
        plan2 = str(rng.choice([x for x in PLANS if x != plan1]))
        sub_rows.append((sub_id, vid, plan1, PLAN_PRICE[plan1], start, switch_date, "Switched"))
        sub_id += 1
        last_status = "Cancelled" if pd.notna(final_end) else "Active"
        sub_rows.append((sub_id, vid, plan2, PLAN_PRICE[plan2],
                         switch_date + pd.Timedelta(days=1), final_end, last_status))
        sub_id += 1
    else:
        status = "Cancelled" if pd.notna(final_end) else "Active"
        sub_rows.append((sub_id, vid, plan1, PLAN_PRICE[plan1], start, final_end, status))
        sub_id += 1

    vinfo.append({"viewer_id": vid, "start": start, "span_end": span_end,
                  "plan1": plan1, "plan2": plan2, "switch_date": switch_date})

subscriptions = pd.DataFrame(sub_rows, columns=[
    "subscription_id", "viewer_id", "plan_type", "monthly_price",
    "subscription_start_date", "subscription_end_date", "subscription_status"])

viewers = pd.DataFrame({
    "viewer_id": np.arange(1, N_VIEWERS + 1),
    "age_group": age,
    "country": viewer_country,
    "registration_date": reg_dates,
    "subscription_plan": [v["plan2"] or v["plan1"] for v in vinfo],   # latest plan
})

# ---------------------------------------------------------------
# 5. VIEWING ACTIVITY
# ---------------------------------------------------------------
SESSION_RATE = {"casual": 1.2, "regular": 3.5, "binge": 7.0}    # sessions per active month
EXTRA_EPISODES = {"casual": 0.3, "regular": 0.8, "binge": 2.5}  # average extra episodes
COMPLETE_P = {"casual": 0.45, "regular": 0.60, "binge": 0.70}
TV_BOOST = {"casual": 0.7, "regular": 1.2, "binge": 2.0}
DEVICES = ["Smart TV", "Mobile", "Laptop", "Tablet"]
HOUR_W = np.array([1.0, 0.6, 0.3, 0.2, 0.2, 0.3, 0.6, 1.0, 1.0, 0.9, 0.9, 1.0,
                   1.4, 1.4, 1.1, 1.1, 1.3, 1.8, 2.8, 4.0, 5.5, 6.0, 4.5, 2.5])
HOUR_P = HOUR_W / HOUR_W.sum()
gp_norm = genre_pop_arr / genre_pop_arr.sum()

activity = []
session_counter = 0
for i in range(N_VIEWERS):
    vid = i + 1
    prof = profiles[i]
    v = vinfo[i]
    n_days = (v["span_end"] - v["start"]).days + 1
    day_idx = np.arange(n_days)
    w = 0.5 + 0.5 * np.exp(-day_idx / 240)              # engagement fades slowly over time
    n_sessions = int(rng.poisson(SESSION_RATE[prof] * n_days / 30 * w.mean()))
    if n_sessions == 0:
        continue

    days = rng.choice(day_idx, size=n_sessions, p=w / w.sum())
    dates = v["start"] + pd.to_timedelta(days, unit="D")
    hours = rng.choice(24, size=n_sessions, p=HOUR_P)

    # which plan was active on each session date (matters for device rules)
    if v["plan2"] is None:
        plan_at = np.full(n_sessions, v["plan1"])
    else:
        plan_at = np.where(dates > v["switch_date"], v["plan2"], v["plan1"])

    # devices: a preferred device 70% of the time; Mobile plan = Mobile/Tablet only
    pref = rng.choice(DEVICES, p=[0.40, 0.35, 0.15, 0.10])
    dev = np.where(rng.random(n_sessions) < 0.7, pref, rng.choice(DEVICES, size=n_sessions))
    mobile_only = rng.choice(["Mobile", "Tablet"], size=n_sessions, p=[0.8, 0.2])
    dev = np.where((plan_at == "Mobile") & ~np.isin(dev, ["Mobile", "Tablet"]), mobile_only, dev)

    # what each session watches: popularity x favourite genres x home country x TV preference
    fav = rng.choice(genre_ids, size=2, replace=False, p=gp_norm)
    wc = (popularity
          * np.where(np.isin(genre_arr, fav), 4.0, 1.0)
          * np.where(country_arr == viewer_country[i], 1.8, 1.0)
          * np.where(is_tv, TV_BOOST[prof], 1.0))
    chosen = rng.choice(n_content, size=n_sessions, p=wc / wc.sum())

    for k in range(n_sessions):
        session_counter += 1
        c = chosen[k]
        cm = int(content_minutes[c])
        n_eps = min(1 + int(rng.poisson(EXTRA_EPISODES[prof])), 8) if is_tv[c] else 1
        p_done = COMPLETE_P[prof] - (0.0 if is_tv[c] else 0.05)
        done = rng.random(n_eps) < p_done
        pct = np.where(done, rng.uniform(95, 100, n_eps),
                       np.clip(rng.beta(1.5, 2.5, n_eps) * 95, 3, 94))
        watch = np.maximum(np.round(cm * pct / 100, 1), 0.1)
        watch = np.minimum(watch, cm)
        comp = np.minimum(np.round(watch / cm * 100, 1), 100.0)
        for e in range(n_eps):
            activity.append((vid, int(c) + 1, dates[k], int(hours[k]), float(watch[e]),
                             cm, float(comp[e]), str(dev[k]), session_counter))

viewing_activity = pd.DataFrame(activity, columns=[
    "viewer_id", "content_id", "watch_date", "watch_hour", "watch_duration_minutes",
    "content_duration_minutes", "completion_percentage", "device_type", "session_id"])
viewing_activity = viewing_activity.sort_values(
    ["watch_date", "watch_hour", "viewer_id", "session_id"]).reset_index(drop=True)
viewing_activity.insert(0, "viewing_id", np.arange(1, len(viewing_activity) + 1))

# ---------------------------------------------------------------
# 6. RATINGS (only for titles a viewer watched at least 50%)
# ---------------------------------------------------------------
RATE_P = {"casual": 0.25, "regular": 0.35, "binge": 0.50}
viewer_bias = rng.normal(0, 0.4, N_VIEWERS)

watched = viewing_activity[viewing_activity["completion_percentage"] >= 50]
pairs = (watched.groupby(["viewer_id", "content_id"])["watch_date"].max()
         .reset_index().rename(columns={"watch_date": "rating_date"}))
rate_prob = np.array([RATE_P[profiles[v - 1]] for v in pairs["viewer_id"]])
pairs = pairs[rng.random(len(pairs)) < rate_prob].copy()

raw = (quality[pairs["content_id"].to_numpy() - 1]
       + viewer_bias[pairs["viewer_id"].to_numpy() - 1]
       + rng.normal(0, 0.7, len(pairs)))
pairs["rating"] = np.clip(np.round(raw), 1, 5).astype(int)
ratings = pairs.sort_values(["rating_date", "viewer_id", "content_id"]).reset_index(drop=True)
ratings.insert(0, "rating_id", np.arange(1, len(ratings) + 1))
ratings = ratings[["rating_id", "viewer_id", "content_id", "rating", "rating_date"]]

# ---------------------------------------------------------------
# 7. VALIDATION (the script stops if any rule is broken)
# ---------------------------------------------------------------
assert viewers["viewer_id"].is_unique
assert subscriptions["subscription_id"].is_unique
assert viewing_activity["viewing_id"].is_unique
assert ratings["rating_id"].is_unique
assert subscriptions["viewer_id"].isin(viewers["viewer_id"]).all()
assert viewing_activity["viewer_id"].isin(viewers["viewer_id"]).all()
assert viewing_activity["content_id"].isin(content["content_id"]).all()
assert ratings["viewer_id"].isin(viewers["viewer_id"]).all()
assert ratings["content_id"].isin(content["content_id"]).all()
assert not ratings.duplicated(["viewer_id", "content_id"]).any()
assert ratings["rating"].between(1, 5).all()
assert (viewing_activity["watch_duration_minutes"] > 0).all()
assert (viewing_activity["watch_duration_minutes"]
        <= viewing_activity["content_duration_minutes"]).all()
assert viewing_activity["completion_percentage"].between(0, 100).all()
assert viewing_activity["watch_hour"].between(0, 23).all()
assert viewing_activity["watch_date"].between(START_DATE, END_DATE).all()

active_subs = subscriptions[subscriptions["subscription_status"] == "Active"]
assert active_subs["viewer_id"].is_unique, "a viewer can have only one Active subscription"
assert active_subs["subscription_end_date"].isna().all()

s = subscriptions.sort_values(["viewer_id", "subscription_start_date"])
prev_end = s.groupby("viewer_id")["subscription_end_date"].shift()
has_prev = prev_end.notna()
assert (s.loc[has_prev, "subscription_start_date"] > prev_end[has_prev]).all(), "overlap"

spans = pd.DataFrame([{"viewer_id": v["viewer_id"], "span_start": v["start"],
                       "span_end": v["span_end"]} for v in vinfo])
chk = viewing_activity.merge(spans, on="viewer_id")
assert ((chk["watch_date"] >= chk["span_start"]) & (chk["watch_date"] <= chk["span_end"])).all(), \
    "viewing outside subscription period"
print("All validation checks passed.")

# ---------------------------------------------------------------
# 8. SAVE (dates as YYYY-MM-DD text, which MySQL understands)
# ---------------------------------------------------------------
def fmt(df, cols):
    df = df.copy()
    for c in cols:
        df[c] = pd.to_datetime(df[c]).dt.strftime("%Y-%m-%d")
    return df

fmt(viewers, ["registration_date"]).to_csv(OUT_DIR + "viewers.csv", index=False)
fmt(subscriptions, ["subscription_start_date", "subscription_end_date"]).to_csv(
    OUT_DIR + "subscriptions.csv", index=False)
fmt(viewing_activity, ["watch_date"]).to_csv(OUT_DIR + "viewing_activity.csv", index=False)
fmt(ratings, ["rating_date"]).to_csv(OUT_DIR + "ratings.csv", index=False)

with open(OUT_DIR + "SYNTHETIC_DATA_NOTICE.txt", "w") as f:
    f.write("SYNTHETIC DATA NOTICE\n"
            "viewers, subscriptions, viewing_activity and ratings are SIMULATED by "
            "python/data_generator.py (seed 42).\n"
            "They are not real Netflix or real-platform usage. Only the title catalogue "
            "(content, genres) comes from the public Kaggle Netflix dataset.\n"
            "TV episode lengths are an assumption (25-60 min). Prices are assumed USD values.\n"
            "Simulated period: 2025-01-01 to 2026-11-30.\n")

# ---------------------------------------------------------------
# 9. SUMMARY
# ---------------------------------------------------------------
print("\nviewers:", viewers.shape, "| subscriptions:", subscriptions.shape,
      "| viewing_activity:", viewing_activity.shape, "| ratings:", ratings.shape)
print("\nSubscription status:")
print(subscriptions["subscription_status"].value_counts())
print("\nCurrent plan of each viewer:")
print(viewers["subscription_plan"].value_counts())
print("\nAverage completion %:", round(viewing_activity["completion_percentage"].mean(), 1))
rows_per_session = viewing_activity.groupby("session_id").size()
print("Sessions with 2+ viewing records:", round((rows_per_session > 1).mean() * 100, 1), "%")
print("Total watch hours:", round(viewing_activity["watch_duration_minutes"].sum() / 60))
print("Average rating:", round(ratings["rating"].mean(), 2))
print("\nDevice split:")
print(viewing_activity["device_type"].value_counts())
print("\nFirst 5 viewing records:")
print(viewing_activity.head())