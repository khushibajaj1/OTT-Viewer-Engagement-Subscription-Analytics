"""
export_powerbi.py
Builds the star-schema CSV files for Power BI and Tableau in data/powerbi/.
Catalogue = REAL (Kaggle). Viewers, viewing, subscriptions, ratings = SIMULATED.
"""
import os

import numpy as np
import pandas as pd

from analysis import COMPLETED_AT, load_tables, monthly_subscriptions, viewer_segments

OUT = "data/powerbi/"
START, END = pd.Timestamp("2025-01-01"), pd.Timestamp("2026-11-30")
os.makedirs(OUT, exist_ok=True)

t = load_tables()
content, genres, viewers = t["content"], t["genres"], t["viewers"]
subs, va, ratings = t["subscriptions"], t["viewing_activity"], t["ratings"]

# ---------------- dim_date: one row per day ----------------
d = pd.date_range(START, END, freq="D")
dim_date = pd.DataFrame({"date": d})
dim_date["year"] = d.year
dim_date["month_number"] = d.month
dim_date["month_name"] = d.strftime("%b")
dim_date["year_month"] = d.strftime("%Y-%m")
dim_date["month_start"] = d.to_period("M").to_timestamp()
dim_date["day_of_week"] = d.strftime("%a")
dim_date["day_of_week_number"] = d.dayofweek + 1          # Monday = 1
dim_date["is_month_end"] = d.is_month_end.astype(int)

# ---------------- dim_content ----------------
dc = content.merge(genres, on="genre_id")
dc["release_period"] = pd.cut(
    dc["release_year"], bins=[0, 1999, 2009, 2017, 2019, 3000],
    labels=["1. Before 2000", "2. 2000-2009", "3. 2010-2017",
            "4. 2018-2019", "5. 2020 and later"]).astype(str)
dim_content = dc[["content_id", "title", "content_type", "genre_name", "release_year",
                  "release_period", "country", "maturity_rating",
                  "duration_minutes", "seasons"]].rename(columns={"country": "production_country"})
dim_content["duration_minutes"] = dim_content["duration_minutes"].astype("Int64")
dim_content["seasons"] = dim_content["seasons"].astype("Int64")

# ---------------- dim_viewer (with segment, same rule as SQL Q24) ----------------
seg = viewer_segments(va)[["viewer_id", "sessions_per_active_month", "segment"]]
final = (subs.sort_values(["viewer_id", "subscription_start_date"])
             .groupby("viewer_id").tail(1)[["viewer_id", "subscription_status"]]
             .rename(columns={"subscription_status": "final_status"}))
dim_viewer = viewers.merge(seg, on="viewer_id", how="left").merge(final, on="viewer_id")
dim_viewer["segment"] = dim_viewer["segment"].fillna("No viewing")
dim_viewer["segment_order"] = dim_viewer["segment"].map(
    {"Casual": 1, "Regular": 2, "Binge": 3, "No viewing": 4})
dim_viewer["sessions_per_active_month"] = dim_viewer["sessions_per_active_month"].round(2)
dim_viewer["cohort_month"] = dim_viewer["registration_date"].dt.to_period("M").dt.to_timestamp()
dim_viewer = dim_viewer.rename(columns={"country": "viewer_country",
                                        "subscription_plan": "current_plan"})

# ---------------- dim_plan and dim_device ----------------
dim_plan = pd.DataFrame({"plan_type": ["Mobile", "Basic", "Standard", "Premium"],
                         "monthly_price": [3.99, 7.99, 12.99, 17.99],
                         "plan_order": [1, 2, 3, 4]})
dim_device = pd.DataFrame({"device_type": ["Smart TV", "Mobile", "Laptop", "Tablet"]})

# ---------------- fact_viewing ----------------
fv = va.copy()
fv["is_completed"] = (fv["completion_percentage"] >= COMPLETED_AT).astype(int)
fv["records_in_session"] = fv.groupby("session_id")["viewing_id"].transform("size")
fv["is_binge_session"] = (fv["records_in_session"] >= 2).astype(int)
fact_viewing = fv[["viewing_id", "viewer_id", "content_id", "watch_date", "watch_hour",
                   "watch_duration_minutes", "content_duration_minutes",
                   "completion_percentage", "is_completed", "device_type", "session_id",
                   "records_in_session", "is_binge_session"]]

# ---------------- fact_ratings ----------------
fact_ratings = ratings[["rating_id", "viewer_id", "content_id", "rating", "rating_date"]]

# ---------------- fact_subscription_months: one row per active subscription per month-end ----------------
parts = []
end_col = subs["subscription_end_date"]
for p in pd.period_range("2025-01", "2026-11", freq="M"):
    me = p.to_timestamp(how="end").normalize()
    active = ((subs["subscription_start_date"] <= me)
              & (end_col.isna() | (end_col > me)
                 | ((subs["subscription_status"] == "Switched") & (end_col >= me))))
    x = subs.loc[active, ["subscription_id", "viewer_id", "plan_type", "monthly_price"]].copy()
    x["month_end_date"] = me
    parts.append(x)
fsm = pd.concat(parts, ignore_index=True)
fact_sub_months = fsm[["subscription_id", "viewer_id", "month_end_date", "plan_type", "monthly_price"]]

# ---------------- fact_subscription_events: New and Cancelled ----------------
first = (subs.sort_values(["viewer_id", "subscription_start_date"])
             .groupby("viewer_id").head(1))
new = first[["subscription_id", "viewer_id", "plan_type", "subscription_start_date"]].rename(
    columns={"subscription_start_date": "event_date"})
new["event_type"] = "New"
canc = subs[subs["subscription_status"] == "Cancelled"][
    ["subscription_id", "viewer_id", "plan_type", "subscription_end_date"]].rename(
    columns={"subscription_end_date": "event_date"})
canc["event_type"] = "Cancelled"
events = pd.concat([new, canc]).sort_values(["event_date", "viewer_id"]).reset_index(drop=True)
events.insert(0, "event_id", np.arange(1, len(events) + 1))
fact_sub_events = events[["event_id", "subscription_id", "viewer_id", "event_date",
                          "event_type", "plan_type"]]

# ---------------- cohort_retention (same logic as notebook 05) ----------------
v = viewers[["viewer_id", "registration_date"]].copy()
v["cohort_month"] = v["registration_date"].dt.to_period("M").dt.to_timestamp()
cohort_size = v.groupby("cohort_month").size()

a = va[["viewer_id", "watch_date"]].copy()
a["activity_month"] = a["watch_date"].dt.to_period("M").dt.to_timestamp()
a = a.drop_duplicates(["viewer_id", "activity_month"]).merge(
    v[["viewer_id", "cohort_month"]], on="viewer_id")
a["month_number"] = ((a["activity_month"].dt.year - a["cohort_month"].dt.year) * 12
                     + (a["activity_month"].dt.month - a["cohort_month"].dt.month))
active_tbl = (a.groupby(["cohort_month", "month_number"])["viewer_id"].nunique()
                .unstack(fill_value=0)
                .reindex(index=cohort_size.index, columns=range(0, 23), fill_value=0))
coh = active_tbl.reset_index().melt(id_vars="cohort_month", var_name="month_number",
                                    value_name="active_viewers")
coh["month_number"] = coh["month_number"].astype(int)
coh["cohort_viewers"] = coh["cohort_month"].map(cohort_size)
coh["max_month"] = (2026 - coh["cohort_month"].dt.year) * 12 + (11 - coh["cohort_month"].dt.month)
coh = coh[coh["month_number"] <= coh["max_month"]].copy()      # drop months not yet happened
coh["retention_pct"] = (coh["active_viewers"] / coh["cohort_viewers"] * 100).round(1)
coh["cohort"] = coh["cohort_month"].dt.strftime("%Y-%m")
cohort_retention = (coh[["cohort", "cohort_month", "cohort_viewers", "month_number",
                         "active_viewers", "retention_pct"]]
                    .sort_values(["cohort_month", "month_number"]).reset_index(drop=True))

# ---------------- CHECKS ----------------
ok_all = True
def check(name, cond):
    global ok_all
    ok_all = ok_all and bool(cond)
    print(f"[{'OK  ' if cond else 'FAIL'}] {name}")

check("fact_viewing rows = 98,201", len(fact_viewing) == 98201)
check("watch hours = 68,549", round(fact_viewing["watch_duration_minutes"].sum() / 60) == 68549)
check("sessions = 53,364", fact_viewing["session_id"].nunique() == 53364)
check("completion rate = 63.8%", round(fact_viewing["is_completed"].mean() * 100, 1) == 63.8)
check("every viewing date exists in dim_date", fact_viewing["watch_date"].isin(dim_date["date"]).all())
check("every viewing viewer/content exists in dims",
      fact_viewing["viewer_id"].isin(dim_viewer["viewer_id"]).all()
      and fact_viewing["content_id"].isin(dim_content["content_id"]).all())
check("dim keys are unique",
      dim_viewer["viewer_id"].is_unique and dim_content["content_id"].is_unique
      and dim_date["date"].is_unique)
check("segments: Casual 1171, Regular 1052, Binge 182, No viewing 95",
      dim_viewer["segment"].value_counts().to_dict()
      == {"Casual": 1171, "Regular": 1052, "Binge": 182, "No viewing": 95})
ms = monthly_subscriptions(subs)
chk = fact_sub_months.groupby("month_end_date").agg(n=("subscription_id", "count"),
                                                    mrr=("monthly_price", "sum"))
check("one active row per viewer per month-end",
      not fact_sub_months.duplicated(["viewer_id", "month_end_date"]).any())
check("monthly active subscribers match analysis.py",
      (chk["n"].to_numpy() == ms["active_subscribers"].to_numpy()).all())
check("monthly MRR matches analysis.py", np.allclose(chk["mrr"].to_numpy(), ms["mrr"].to_numpy()))
check("New events = 2,500 (one per viewer)", (fact_sub_events["event_type"] == "New").sum() == 2500)
check("event dates exist in dim_date", fact_sub_events["event_date"].isin(dim_date["date"]).all())
idx = coh["cohort_month"].dt.year * 12 + coh["cohort_month"].dt.month - 1 + coh["month_number"]
check("cohort table: active viewers in 2025-06 = 403",
      coh.loc[idx == 2025 * 12 + 5, "active_viewers"].sum() == 403)

# ---------------- SAVE ----------------
files = {"dim_date": dim_date, "dim_content": dim_content, "dim_viewer": dim_viewer,
         "dim_plan": dim_plan, "dim_device": dim_device, "fact_viewing": fact_viewing,
         "fact_ratings": fact_ratings, "fact_subscription_months": fact_sub_months,
         "fact_subscription_events": fact_sub_events, "cohort_retention": cohort_retention}
print()
for name, df in files.items():
    df.to_csv(OUT + name + ".csv", index=False)
    print(f"saved {name}.csv: {len(df)} rows, {df.shape[1]} columns")
print("\nALL CHECKS PASSED." if ok_all else "\nAT LEAST ONE CHECK FAILED - paste this output.")