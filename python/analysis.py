"""
analysis.py
Rebuilds the SQL reference metrics in Pandas and compares them with the
numbers MySQL gave us. viewers/subscriptions/viewing/ratings are SIMULATED.
Other notebooks will import the functions in this file.
"""
import numpy as np
import pandas as pd

PROC = "data/processed/"
END_DATE = pd.Timestamp("2026-11-30")

# Segment thresholds (sessions per active month): same as SQL Q24
CASUAL_BELOW, REGULAR_BELOW = 2.5, 5.5
COMPLETED_AT = 95   # a viewing record counts as completed at >= 95%


def load_tables(path=PROC):
    """Read the 7 CSVs; dates are read as real dates."""
    return {
        "content": pd.read_csv(path + "content.csv"),
        "genres": pd.read_csv(path + "genres.csv"),
        "viewers": pd.read_csv(path + "viewers.csv", parse_dates=["registration_date"]),
        "subscriptions": pd.read_csv(
            path + "subscriptions.csv",
            parse_dates=["subscription_start_date", "subscription_end_date"]),
        "viewing_activity": pd.read_csv(path + "viewing_activity.csv", parse_dates=["watch_date"]),
        "ratings": pd.read_csv(path + "ratings.csv", parse_dates=["rating_date"]),
    }


def headline_kpis(va):
    """Records, sessions, watch hours, completion rate."""
    completed = (va["completion_percentage"] >= COMPLETED_AT).sum()
    return {
        "viewing_records": len(va),
        "viewers_who_watched": va["viewer_id"].nunique(),
        "total_sessions": va["session_id"].nunique(),
        "total_watch_hours": va["watch_duration_minutes"].sum() / 60,
        "completion_rate_pct": completed / len(va) * 100,
    }


def binge_session_pct(va):
    """% of sessions with 2+ viewing records."""
    per_session = va.groupby("session_id").size()
    return (per_session >= 2).mean() * 100


def monthly_active_viewers(va):
    """Distinct viewers per calendar month."""
    return va.groupby(va["watch_date"].dt.to_period("M"))["viewer_id"].nunique()


def viewer_segments(va):
    """One row per viewer who watched: sessions per active month and the segment."""
    vm = (va.assign(month=va["watch_date"].dt.to_period("M"))
            .groupby(["viewer_id", "month"])["session_id"].nunique()
            .reset_index(name="sessions"))
    lvl = vm.groupby("viewer_id").agg(total_sessions=("sessions", "sum"),
                                      active_months=("month", "count")).reset_index()
    lvl["sessions_per_active_month"] = lvl["total_sessions"] / lvl["active_months"]
    lvl["segment"] = np.select(
        [lvl["sessions_per_active_month"] < CASUAL_BELOW,
         lvl["sessions_per_active_month"] < REGULAR_BELOW],
        ["Casual", "Regular"], default="Binge")
    return lvl


def repeat_and_inactive(viewers, va):
    """Repeat viewers (2+ active months) and inactive viewers (60+ days quiet)."""
    w = va.groupby("viewer_id").agg(
        last_watch=("watch_date", "max"),
        active_months=("watch_date", lambda s: s.dt.to_period("M").nunique()))
    v = viewers[["viewer_id"]].merge(w, on="viewer_id", how="left")
    cutoff = END_DATE - pd.Timedelta(days=60)
    inactive = v["last_watch"].isna() | (v["last_watch"] < cutoff)
    return {"never_watched": int(v["last_watch"].isna().sum()),
            "repeat_viewers": int((v["active_months"] >= 2).sum()),
            "inactive_viewers": int(inactive.sum())}


def monthly_subscriptions(subs):
    """Same logic as the SQL view v_monthly_subscriptions."""
    first_start = subs.groupby("viewer_id")["subscription_start_date"].min()
    new = first_start.dt.to_period("M").value_counts()
    cancelled = (subs[subs["subscription_status"] == "Cancelled"]
                 ["subscription_end_date"].dt.to_period("M").value_counts())
    rows = []
    for p in pd.period_range("2025-01", "2026-11", freq="M"):
        me = p.to_timestamp(how="end").normalize()      # month-end date
        end = subs["subscription_end_date"]
        active = ((subs["subscription_start_date"] <= me)
                  & (end.isna() | (end > me)
                     | ((subs["subscription_status"] == "Switched") & (end >= me))))
        rows.append({"month": str(p),
                     "new_subscribers": int(new.get(p, 0)),
                     "cancelled_subscribers": int(cancelled.get(p, 0)),
                     "active_subscribers": int(active.sum()),
                     "mrr": round(float(subs.loc[active, "monthly_price"].sum()), 2)})
    m = pd.DataFrame(rows)
    m["running_net_adds"] = (m["new_subscribers"] - m["cancelled_subscribers"]).cumsum()
    return m


def compare(name, python_value, sql_value, tol):
    """Print one OK/FAIL line comparing Python with the SQL reference."""
    ok = abs(python_value - sql_value) <= tol
    print(f"[{'OK  ' if ok else 'FAIL'}] {name}: Python {python_value:,.1f} | SQL {sql_value:,.1f}")
    return ok


if __name__ == "__main__":
    t = load_tables()
    va, viewers, subs = t["viewing_activity"], t["viewers"], t["subscriptions"]
    results = []

    k = headline_kpis(va)
    results += [
        compare("viewing records", k["viewing_records"], 98201, 0),
        compare("viewers who watched", k["viewers_who_watched"], 2405, 0),
        compare("total sessions", k["total_sessions"], 53364, 0),
        compare("total watch hours", k["total_watch_hours"], 68549, 1),
        compare("completion rate %", k["completion_rate_pct"], 63.8, 0.05),
        compare("binge session %", binge_session_pct(va), 36.6, 0.05),
    ]

    mav = monthly_active_viewers(va)
    results += [
        compare("MAV 2025-01", mav[pd.Period("2025-01")], 42, 0),
        compare("MAV 2025-06", mav[pd.Period("2025-06")], 403, 0),
        compare("MAV 2025-10", mav[pd.Period("2025-10")], 642, 0),
    ]

    seg = viewer_segments(va)["segment"].value_counts()
    results += [
        compare("Casual viewers", seg["Casual"], 1171, 0),
        compare("Regular viewers", seg["Regular"], 1052, 0),
        compare("Binge viewers", seg["Binge"], 182, 0),
    ]

    r = repeat_and_inactive(viewers, va)
    results += [
        compare("never watched", r["never_watched"], 95, 0),
        compare("repeat viewers", r["repeat_viewers"], 2148, 0),
        compare("inactive viewers", r["inactive_viewers"], 989, 0),
    ]

    print("\nSUBSCRIPTIONS (compare these with your Q30-Q32 results)")
    final = subs[subs["subscription_status"].isin(["Active", "Cancelled"])]
    print(final["subscription_status"].value_counts().to_string())
    m = monthly_subscriptions(subs)
    print("\nFirst 3 and last 3 months:")
    print(m.head(3).to_string(index=False))
    print(m.tail(3).to_string(index=False))
    print("Self-check (running net adds == active subscribers) in every month:",
          bool((m["running_net_adds"] == m["active_subscribers"]).all()))

    print("\n" + ("ALL CHECKS MATCH SQL." if all(results)
                  else "AT LEAST ONE CHECK FAILED - paste this output."))