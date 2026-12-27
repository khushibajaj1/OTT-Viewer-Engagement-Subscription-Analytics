"""
final_summary.py
Calculates every headline number used in the README, the findings and the interview story.
Nothing is typed in by hand: all values come from data/processed/.
Catalogue facts are REAL (public Kaggle data). Everything about viewers, viewing,
ratings and subscriptions is SIMULATED.
"""
import pandas as pd

from analysis import (binge_session_pct, headline_kpis, load_tables,
                      monthly_subscriptions, repeat_and_inactive, viewer_segments)

ORDER = ["Casual", "Regular", "Binge"]
t = load_tables()
content = t["content"].merge(t["genres"], on="genre_id")
content["release_period"] = pd.cut(
    content["release_year"], bins=[0, 1999, 2009, 2017, 2019, 3000],
    labels=["1. Before 2000", "2. 2000-2009", "3. 2010-2017",
            "4. 2018-2019", "5. 2020 and later"]).astype(str)
viewers, subs = t["viewers"], t["subscriptions"]
va, ratings = t["viewing_activity"], t["ratings"]
va_c = va.merge(content[["content_id", "title", "content_type", "genre_name",
                         "release_period"]], on="content_id")

out = []


def line(text=""):
    print(text)
    out.append(str(text))


def block(df):
    line(df.round(1).to_string())
    line()


line("# STREAMSCOPE KEY NUMBERS")
line("Catalogue = REAL (Kaggle sample of 1,200 titles). Viewers, viewing, ratings and "
     "subscriptions = SIMULATED (seed 42). Prices are assumed USD.\n")

# ---------------- 1. catalogue (real) ----------------
line("## 1. Catalogue (REAL)")
split = content["content_type"].value_counts()
line(f"- Titles: {len(content):,}; Movies {split['Movie']} ({split['Movie']/len(content)*100:.1f}%), "
     f"TV Shows {split['TV Show']} ({split['TV Show']/len(content)*100:.1f}%)")
line("- Top 5 production countries (first listed): "
     + ", ".join(f"{c} {n}" for c, n in content["country"].value_counts().head(5).items()))
line("- Top 5 primary genres by number of titles: "
     + ", ".join(f"{g} {n}" for g, n in content["genre_name"].value_counts().head(5).items()))
line()

# ---------------- 2. viewing (simulated) ----------------
k = headline_kpis(va)
line("## 2. Viewing (SIMULATED)")
line(f"- Viewing records {k['viewing_records']:,}; viewers who watched {k['viewers_who_watched']:,} of "
     f"{len(viewers):,} registered; sessions {k['total_sessions']:,}")
line(f"- Watch hours {k['total_watch_hours']:,.0f}; completion rate (>=95%) {k['completion_rate_pct']:.1f}%; "
     f"binge sessions {binge_session_pct(va):.1f}% of sessions")
line(f"- Average minutes per viewing record {va['watch_duration_minutes'].mean():.1f}; "
     f"sessions per viewer {k['total_sessions']/k['viewers_who_watched']:.1f}; "
     f"watch hours per viewer {k['total_watch_hours']/k['viewers_who_watched']:.1f}")
line(f"- Ratings {len(ratings):,}; average {ratings['rating'].mean():.2f}; "
     f"share rated 4 or 5: {(ratings['rating'] >= 4).mean()*100:.1f}%")
line()

line("Movies vs TV Shows (watch hours, completion %, average rating):")
bt = va_c.groupby("content_type").agg(
    watch_hours=("watch_duration_minutes", lambda s: s.sum() / 60),
    records=("viewing_id", "count"),
    completion_pct=("completion_percentage", lambda s: (s >= 95).mean() * 100))
rt = ratings.merge(content[["content_id", "content_type"]], on="content_id")
bt["avg_rating"] = rt.groupby("content_type")["rating"].mean()
block(bt)

line("Top 5 genres by watch hours (primary genre):")
gh = (va_c.groupby("genre_name")["watch_duration_minutes"].sum() / 60).nlargest(5).rename("watch_hours")
gh = gh.to_frame()
gh["pct_of_hours"] = gh["watch_hours"] / (va["watch_duration_minutes"].sum() / 60) * 100
block(gh)

line("Top 5 genres by unique viewers:")
block(va_c.groupby("genre_name")["viewer_id"].nunique().nlargest(5).rename("unique_viewers").to_frame())

line("Genres by average rating (30+ ratings only; differences are small and noisy):")
rg = ratings.merge(content[["content_id", "genre_name"]], on="content_id")
rg = rg.groupby("genre_name")["rating"].agg(ratings="count", avg_rating="mean")
block(rg[rg["ratings"] >= 30].sort_values("avg_rating", ascending=False).head(5))

line("Release period (titles, watch hours, watch hours per title):")
rp = content.groupby("release_period").size().rename("titles").to_frame()
rp["watch_hours"] = va_c.groupby("release_period")["watch_duration_minutes"].sum() / 60
rp["hours_per_title"] = rp["watch_hours"] / rp["titles"]
block(rp)

line("Top 10 titles by watch hours:")
top = va_c.groupby("title").agg(watch_hours=("watch_duration_minutes", lambda s: s.sum() / 60),
                                viewers=("viewer_id", "nunique")).nlargest(10, "watch_hours")
block(top)

line("Busiest 3 hours of the day (sessions):")
block(va.groupby("watch_hour")["session_id"].nunique().nlargest(3).rename("sessions").to_frame())
line("Watch hours share by device (%):")
block((va.groupby("device_type")["watch_duration_minutes"].sum()
       / va["watch_duration_minutes"].sum() * 100).sort_values(ascending=False).rename("pct").to_frame())

# ---------------- 3. segments ----------------
hrs = (va.groupby("viewer_id")["watch_duration_minutes"].sum() / 60).rename("watch_hours").reset_index()
final = (subs.sort_values(["viewer_id", "subscription_start_date"])
             .groupby("viewer_id").tail(1)[["viewer_id", "subscription_status"]])
seg = viewer_segments(va).merge(hrs, on="viewer_id").merge(final, on="viewer_id")
sess = (va.groupby("session_id").agg(viewer_id=("viewer_id", "first"), records=("viewing_id", "count"))
          .reset_index().merge(seg[["viewer_id", "segment"]], on="viewer_id"))
st = seg.groupby("segment").agg(
    viewers=("viewer_id", "count"), watch_hours=("watch_hours", "sum"),
    pct_cancelled=("subscription_status", lambda s: (s == "Cancelled").mean() * 100)).reindex(ORDER)
st["pct_viewers"] = st["viewers"] / st["viewers"].sum() * 100
st["pct_watch_hours"] = st["watch_hours"] / st["watch_hours"].sum() * 100
st["pct_binge_sessions"] = sess.groupby("segment")["records"].apply(lambda s: (s >= 2).mean() * 100)
line("## 3. Viewer segments (SIMULATED; Casual <2.5, Regular 2.5-5.5, Binge >=5.5 sessions per active month)")
block(st[["viewers", "pct_viewers", "pct_watch_hours", "pct_binge_sessions", "pct_cancelled"]])

# ---------------- 4. retention ----------------
r = repeat_and_inactive(viewers, va)
line("## 4. Retention (SIMULATED)")
line(f"- Never watched {r['never_watched']}; repeat viewers (2+ active months) {r['repeat_viewers']:,} = "
     f"{r['repeat_viewers']/k['viewers_who_watched']*100:.1f}% of those who watched")
line(f"- Inactive viewers (no viewing in last 60 days, or never) {r['inactive_viewers']:,} = "
     f"{r['inactive_viewers']/len(viewers)*100:.1f}% of registered viewers")
v = viewers[["viewer_id", "registration_date"]].copy()
v["cohort"] = v["registration_date"].dt.to_period("M")
a = (va[["viewer_id", "watch_date"]].assign(m=lambda d: d["watch_date"].dt.to_period("M"))
       .drop_duplicates(["viewer_id", "m"]).merge(v[["viewer_id", "cohort"]], on="viewer_id"))
a["month_number"] = (a["m"].dt.year - a["cohort"].dt.year) * 12 + (a["m"].dt.month - a["cohort"].dt.month)
last = pd.Period("2026-11", "M")
v["age_months"] = (last.year - v["cohort"].dt.year) * 12 + (last.month - v["cohort"].dt.month)
parts = []
for m in [0, 1, 3, 6, 12]:
    eligible = v.loc[v["age_months"] >= m, "viewer_id"]
    active = a[(a["month_number"] == m) & a["viewer_id"].isin(eligible)]["viewer_id"].nunique()
    parts.append(f"month {m}: {active / len(eligible) * 100:.1f}%")
line("- Average cohort retention (pooled over cohorts old enough): " + ", ".join(parts))
mav = va.groupby(va["watch_date"].dt.to_period("M"))["viewer_id"].nunique()
line(f"- Monthly active viewers: first month {mav.iloc[0]}, peak {mav.max()} in {mav.idxmax()}, last month {mav.iloc[-1]}")
line()

# ---------------- 5. subscriptions ----------------
ms = monthly_subscriptions(subs)
ms["cancel_rate"] = ms["cancelled_subscribers"] / ms["active_subscribers"].shift(1) * 100
status = subs[subs["subscription_status"].isin(["Active", "Cancelled"])]["subscription_status"].value_counts()
total_final = int(status.sum())
line("## 5. Subscriptions and revenue (SIMULATED, assumed USD prices)")
line(f"- Final status per viewer: Active {status['Active']:,}, Cancelled {status['Cancelled']:,} "
     f"(lifetime cancellation {status['Cancelled']/total_final*100:.1f}% of {total_final:,})")
lm = ms.iloc[-1]
pk = ms.loc[ms["mrr"].idxmax()]
line(f"- Active at 2026-11 month-end {int(lm['active_subscribers']):,}; MRR ${lm['mrr']:,.2f}; "
     f"MRR per subscriber ${lm['mrr']/lm['active_subscribers']:.2f}")
line(f"- Peak MRR ${pk['mrr']:,.2f} in {pk['month']}; first month MRR ${ms.iloc[0]['mrr']:,.2f}")
line(f"- Average monthly cancellation rate (2025-02 onward) {ms['cancel_rate'].mean():.2f}%; "
     f"highest {ms['cancel_rate'].max():.2f}% in {ms.loc[ms['cancel_rate'].idxmax(), 'month']}")
act = subs[subs["subscription_status"] == "Active"]
plan = act.groupby("plan_type").agg(subscribers=("viewer_id", "count"), mrr=("monthly_price", "sum"))
plan = plan.reindex(["Mobile", "Basic", "Standard", "Premium"])
plan["pct_subscribers"] = plan["subscribers"] / plan["subscribers"].sum() * 100
plan["pct_mrr"] = plan["mrr"] / plan["mrr"].sum() * 100
line("\nActive subscribers by plan:")
block(plan)
act = act.merge(seg[["viewer_id", "segment"]], on="viewer_id", how="left").merge(
    viewers[["viewer_id", "country"]], on="viewer_id")
act["segment"] = act["segment"].fillna("No viewing")
sm = act.groupby("segment")["monthly_price"].sum().rename("mrr").to_frame()
sm["pct_mrr"] = sm["mrr"] / sm["mrr"].sum() * 100
line("MRR by viewer segment:")
block(sm.sort_values("mrr", ascending=False))
cm = act.groupby("country")["monthly_price"].sum().rename("mrr").to_frame()
cm["pct_mrr"] = cm["mrr"] / cm["mrr"].sum() * 100
line("Top 3 countries by MRR:")
block(cm.sort_values("mrr", ascending=False).head(3))
line("First 3 and last 3 months of the subscription table:")
block(pd.concat([ms.head(3), ms.tail(3)])[["month", "new_subscribers", "cancelled_subscribers",
                                           "active_subscribers", "mrr"]].set_index("month"))

with open("reports/key_numbers.md", "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("Saved to reports/key_numbers.md")