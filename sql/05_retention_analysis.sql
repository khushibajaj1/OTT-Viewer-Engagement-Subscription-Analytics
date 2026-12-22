-- 05_retention_analysis.sql
-- Retention and engagement-over-time queries. viewing_activity is SIMULATED data.
USE OTT_management;

-- ==================== ADVANCED LEVEL ====================

-- Q23. Monthly active viewers (MAV) and month-over-month change
WITH monthly AS (
    SELECT DATE_FORMAT(watch_date, '%Y-%m') AS view_month,
           COUNT(DISTINCT viewer_id)        AS active_viewers
    FROM viewing_activity
    GROUP BY DATE_FORMAT(watch_date, '%Y-%m')
)
SELECT view_month,
       active_viewers,
       LAG(active_viewers) OVER (ORDER BY view_month)                  AS previous_month,
       active_viewers - LAG(active_viewers) OVER (ORDER BY view_month) AS change_vs_previous,
       ROUND(100 * (active_viewers - LAG(active_viewers) OVER (ORDER BY view_month))
             / LAG(active_viewers) OVER (ORDER BY view_month), 1)      AS mom_change_pct
FROM monthly
ORDER BY view_month;

-- Q24. Viewer segments (Casual / Regular / Binge) and how many have cancelled
WITH viewer_month AS (
    SELECT viewer_id,
           DATE_FORMAT(watch_date, '%Y-%m') AS view_month,
           COUNT(DISTINCT session_id)       AS sessions
    FROM viewing_activity
    GROUP BY viewer_id, DATE_FORMAT(watch_date, '%Y-%m')
),
viewer_level AS (
    SELECT viewer_id,
           SUM(sessions)                AS total_sessions,
           COUNT(*)                     AS active_months,
           SUM(sessions) / COUNT(*)     AS sessions_per_active_month
    FROM viewer_month
    GROUP BY viewer_id
),
segmented AS (
    SELECT vl.*,
           CASE WHEN sessions_per_active_month < 2.5 THEN 'Casual'
                WHEN sessions_per_active_month < 5.5 THEN 'Regular'
                ELSE 'Binge'
           END AS segment
    FROM viewer_level vl
)
SELECT s.segment,
       COUNT(*)                                            AS viewers,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)    AS pct_of_viewers,
       ROUND(AVG(s.sessions_per_active_month), 1)          AS avg_sessions_per_active_month,
       ROUND(AVG(s.active_months), 1)                      AS avg_active_months,
       ROUND(100 * SUM(CASE WHEN cx.viewer_id IS NOT NULL THEN 1 ELSE 0 END)
             / COUNT(*), 1)                                AS pct_with_cancellation
FROM segmented s
LEFT JOIN (SELECT DISTINCT viewer_id
           FROM subscriptions
           WHERE subscription_status = 'Cancelled') cx
       ON s.viewer_id = cx.viewer_id
GROUP BY s.segment
ORDER BY FIELD(s.segment, 'Casual', 'Regular', 'Binge');

-- Q25. Cohort retention (long format). Saved as a VIEW so Python, Power BI
-- and Tableau can reuse it. Cohort = month the viewer registered.
CREATE OR REPLACE VIEW v_cohort_retention AS
WITH cohort AS (
    SELECT viewer_id,
           DATE_SUB(registration_date, INTERVAL DAYOFMONTH(registration_date) - 1 DAY) AS cohort_month
    FROM viewers
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS cohort_viewers
    FROM cohort
    GROUP BY cohort_month
),
activity AS (
    SELECT DISTINCT viewer_id,
           DATE_SUB(watch_date, INTERVAL DAYOFMONTH(watch_date) - 1 DAY) AS activity_month
    FROM viewing_activity
),
cohort_activity AS (
    SELECT c.cohort_month,
           TIMESTAMPDIFF(MONTH, c.cohort_month, a.activity_month) AS month_number,
           COUNT(DISTINCT a.viewer_id)                            AS active_viewers
    FROM cohort c
    INNER JOIN activity a ON a.viewer_id = c.viewer_id
    GROUP BY c.cohort_month, TIMESTAMPDIFF(MONTH, c.cohort_month, a.activity_month)
)
SELECT DATE_FORMAT(ca.cohort_month, '%Y-%m')                     AS cohort,
       ca.cohort_month,
       cs.cohort_viewers,
       ca.month_number,
       ca.active_viewers,
       ROUND(100 * ca.active_viewers / cs.cohort_viewers, 1)     AS retention_pct
FROM cohort_activity ca
INNER JOIN cohort_size cs ON ca.cohort_month = cs.cohort_month;

SELECT * FROM v_cohort_retention
ORDER BY cohort_month, month_number;

-- Q25 cross-check: this must equal Q23's active_viewers for 2025-06
SELECT SUM(active_viewers) AS active_viewers_2025_06
FROM v_cohort_retention
WHERE DATE_FORMAT(DATE_ADD(cohort_month, INTERVAL month_number MONTH), '%Y-%m') = '2025-06';

-- Q26. Cohort retention as a readable grid (months 0, 1, 2, 3, 6)
SELECT cohort,
       cohort_viewers,
       MAX(CASE WHEN month_number = 0 THEN retention_pct END) AS month_0,
       MAX(CASE WHEN month_number = 1 THEN retention_pct END) AS month_1,
       MAX(CASE WHEN month_number = 2 THEN retention_pct END) AS month_2,
       MAX(CASE WHEN month_number = 3 THEN retention_pct END) AS month_3,
       MAX(CASE WHEN month_number = 6 THEN retention_pct END) AS month_6
FROM v_cohort_retention
GROUP BY cohort_month, cohort, cohort_viewers
ORDER BY cohort_month;

-- Q27. Repeat viewers and inactive viewers
-- Repeat viewer  = watched in 2+ different calendar months.
-- Inactive viewer = never watched, or last watched more than 60 days before 2026-11-30.
WITH viewer_watch AS (
    SELECT viewer_id,
           MAX(watch_date)                                AS last_watch_date,
           COUNT(DISTINCT DATE_FORMAT(watch_date, '%Y-%m')) AS active_months
    FROM viewing_activity
    GROUP BY viewer_id
)
SELECT COUNT(*)                                                         AS total_viewers,
       SUM(CASE WHEN vw.viewer_id IS NULL THEN 1 ELSE 0 END)            AS never_watched,
       SUM(CASE WHEN vw.active_months >= 2 THEN 1 ELSE 0 END)           AS repeat_viewers,
       ROUND(100 * SUM(CASE WHEN vw.active_months >= 2 THEN 1 ELSE 0 END)
             / SUM(CASE WHEN vw.viewer_id IS NOT NULL THEN 1 ELSE 0 END), 1) AS repeat_rate_pct_of_watchers,
       SUM(CASE WHEN vw.viewer_id IS NULL
                  OR vw.last_watch_date < DATE_SUB('2026-11-30', INTERVAL 60 DAY)
                THEN 1 ELSE 0 END)                                      AS inactive_viewers,
       ROUND(100 * SUM(CASE WHEN vw.viewer_id IS NULL
                              OR vw.last_watch_date < DATE_SUB('2026-11-30', INTERVAL 60 DAY)
                            THEN 1 ELSE 0 END) / COUNT(*), 1)           AS inactive_pct
FROM viewers v
LEFT JOIN viewer_watch vw ON v.viewer_id = vw.viewer_id;

-- Q28. Which genres are associated with repeat viewing? RANK vs DENSE_RANK.
-- Repeat viewing in a genre = the viewer watched that genre on 2+ different days.
WITH viewer_genre AS (
    SELECT va.viewer_id,
           c.genre_id,
           COUNT(DISTINCT va.watch_date) AS days_watched
    FROM viewing_activity va
    INNER JOIN content c ON va.content_id = c.content_id
    GROUP BY va.viewer_id, c.genre_id
),
genre_stats AS (
    SELECT g.genre_name,
           COUNT(*)                                                    AS viewers,
           SUM(CASE WHEN vg.days_watched >= 2 THEN 1 ELSE 0 END)       AS repeat_viewers,
           ROUND(100 * SUM(CASE WHEN vg.days_watched >= 2 THEN 1 ELSE 0 END)
                 / COUNT(*), 1)                                        AS repeat_rate_pct
    FROM viewer_genre vg
    INNER JOIN genres g ON vg.genre_id = g.genre_id
    GROUP BY g.genre_id, g.genre_name
    HAVING COUNT(*) >= 100
)
SELECT genre_name,
       viewers,
       repeat_viewers,
       repeat_rate_pct,
       RANK()       OVER (ORDER BY repeat_rate_pct DESC) AS rank_with_gaps,
       DENSE_RANK() OVER (ORDER BY repeat_rate_pct DESC) AS rank_no_gaps
FROM genre_stats
ORDER BY repeat_rate_pct DESC;

-- Q29. Top 3 titles inside each genre by watch hours (ROW_NUMBER + PARTITION BY)
WITH title_hours AS (
    SELECT c.genre_id,
           c.content_id,
           c.title,
           SUM(va.watch_duration_minutes) / 60 AS watch_hours
    FROM viewing_activity va
    INNER JOIN content c ON va.content_id = c.content_id
    GROUP BY c.genre_id, c.content_id, c.title
),
ranked AS (
    SELECT th.*,
           ROW_NUMBER() OVER (PARTITION BY th.genre_id
                              ORDER BY th.watch_hours DESC, th.content_id) AS rank_in_genre
    FROM title_hours th
)
SELECT g.genre_name,
       r.rank_in_genre,
       r.title,
       ROUND(r.watch_hours, 1) AS watch_hours
FROM ranked r
INNER JOIN genres g ON r.genre_id = g.genre_id
WHERE r.rank_in_genre <= 3
ORDER BY g.genre_name, r.rank_in_genre;