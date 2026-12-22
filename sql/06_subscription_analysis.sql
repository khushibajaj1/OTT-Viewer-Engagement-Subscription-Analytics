-- 06_subscription_analysis.sql
-- Subscription and revenue queries. subscriptions is SIMULATED data; prices are assumed USD.
USE OTT_management;

-- Q30. How many subscribers are active vs cancelled, and what is the lifetime cancellation rate?
-- Every viewer has exactly one FINAL row (Active or Cancelled); 'Switched' rows are old plans.
SELECT COUNT(*)                                                         AS total_subscribers,
       SUM(CASE WHEN subscription_status = 'Active'    THEN 1 ELSE 0 END) AS active_subscribers,
       SUM(CASE WHEN subscription_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_subscribers,
       ROUND(100 * SUM(CASE WHEN subscription_status = 'Cancelled' THEN 1 ELSE 0 END)
             / COUNT(*), 1)                                              AS lifetime_cancellation_pct
FROM subscriptions
WHERE subscription_status IN ('Active', 'Cancelled');

-- ===== RUN THIS BLOCK FIRST (select from CREATE to the semicolon, press Ctrl+Enter) =====
-- Monthly subscription summary, saved as a VIEW for Python, Power BI and Tableau.
CREATE OR REPLACE VIEW v_monthly_subscriptions AS
WITH RECURSIVE months AS (
    SELECT DATE('2025-01-01') AS month_start
    UNION ALL
    SELECT DATE_ADD(month_start, INTERVAL 1 MONTH)
    FROM months
    WHERE month_start < '2026-11-01'
),
first_sub AS (
    SELECT viewer_id, MIN(subscription_start_date) AS first_start
    FROM subscriptions
    GROUP BY viewer_id
),
new_by_month AS (
    SELECT DATE_SUB(first_start, INTERVAL DAYOFMONTH(first_start) - 1 DAY) AS month_start,
           COUNT(*) AS new_subscribers
    FROM first_sub
    GROUP BY DATE_SUB(first_start, INTERVAL DAYOFMONTH(first_start) - 1 DAY)
),
cancel_by_month AS (
    SELECT DATE_SUB(subscription_end_date, INTERVAL DAYOFMONTH(subscription_end_date) - 1 DAY) AS month_start,
           COUNT(*) AS cancelled_subscribers
    FROM subscriptions
    WHERE subscription_status = 'Cancelled'
    GROUP BY DATE_SUB(subscription_end_date, INTERVAL DAYOFMONTH(subscription_end_date) - 1 DAY)
),
active_by_month AS (
    SELECT m.month_start,
           COUNT(*)             AS active_subscribers,
           SUM(s.monthly_price) AS mrr
    FROM months m
    INNER JOIN subscriptions s
            ON s.subscription_start_date <= LAST_DAY(m.month_start)
           AND (s.subscription_end_date IS NULL OR s.subscription_end_date > LAST_DAY(m.month_start))
    GROUP BY m.month_start
)
SELECT m.month_start,
       DATE_FORMAT(m.month_start, '%Y-%m')        AS month_label,
       COALESCE(n.new_subscribers, 0)             AS new_subscribers,
       COALESCE(c.cancelled_subscribers, 0)       AS cancelled_subscribers,
       COALESCE(a.active_subscribers, 0)          AS active_subscribers,
       COALESCE(a.mrr, 0)                         AS mrr
FROM months m
LEFT JOIN new_by_month    n ON m.month_start = n.month_start
LEFT JOIN cancel_by_month c ON m.month_start = c.month_start
LEFT JOIN active_by_month a ON m.month_start = a.month_start;
-- ===== END OF VIEW BLOCK =====

-- Q31. Monthly subscription trend with a running total, and a self-check
SELECT month_label,
       new_subscribers,
       cancelled_subscribers,
       new_subscribers - cancelled_subscribers                          AS net_adds,
       SUM(new_subscribers - cancelled_subscribers) OVER (ORDER BY month_start) AS running_net_adds,
       active_subscribers                                               AS active_at_month_end,
       CASE WHEN SUM(new_subscribers - cancelled_subscribers) OVER (ORDER BY month_start)
                 = active_subscribers THEN 'OK' ELSE 'MISMATCH' END     AS check_result
FROM v_monthly_subscriptions
ORDER BY month_start;

-- Q32. Monthly recurring revenue (MRR), month-over-month growth, and revenue per subscriber
SELECT month_label,
       active_subscribers,
       mrr,
       LAG(mrr) OVER (ORDER BY month_start)                              AS previous_mrr,
       ROUND(100 * (mrr - LAG(mrr) OVER (ORDER BY month_start))
             / NULLIF(LAG(mrr) OVER (ORDER BY month_start), 0), 1)       AS mom_mrr_growth_pct,
       ROUND(mrr / NULLIF(active_subscribers, 0), 2)                     AS revenue_per_subscriber
FROM v_monthly_subscriptions
ORDER BY month_start;

-- Q33. Monthly cancellation rate = cancellations / subscribers at the end of the previous month
SELECT month_label,
       LAG(active_subscribers) OVER (ORDER BY month_start)               AS opening_subscribers,
       cancelled_subscribers,
       ROUND(100 * cancelled_subscribers
             / NULLIF(LAG(active_subscribers) OVER (ORDER BY month_start), 0), 2)
                                                                         AS monthly_cancellation_pct
FROM v_monthly_subscriptions
ORDER BY month_start;

-- Q33b. Average monthly cancellation rate (2025-02 onward; January has no opening base)
WITH r AS (
    SELECT 100 * cancelled_subscribers
           / NULLIF(LAG(active_subscribers) OVER (ORDER BY month_start), 0) AS rate
    FROM v_monthly_subscriptions
)
SELECT ROUND(AVG(rate), 2) AS avg_monthly_cancellation_pct
FROM r
WHERE rate IS NOT NULL;

-- Q34. Which plans are most popular among current (Active) subscribers, and how much MRR do they bring?
SELECT plan_type,
       COUNT(*)                                               AS active_subscribers,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)       AS pct_of_subscribers,
       SUM(monthly_price)                                     AS mrr,
       ROUND(100 * SUM(monthly_price)
             / SUM(SUM(monthly_price)) OVER (), 1)            AS pct_of_mrr
FROM subscriptions
WHERE subscription_status = 'Active'
GROUP BY plan_type
ORDER BY mrr DESC;

-- Q35. Which viewer segments contribute the most revenue? (segments defined exactly as in Q24)
WITH viewer_month AS (
    SELECT viewer_id,
           DATE_FORMAT(watch_date, '%Y-%m') AS view_month,
           COUNT(DISTINCT session_id)       AS sessions
    FROM viewing_activity
    GROUP BY viewer_id, DATE_FORMAT(watch_date, '%Y-%m')
),
viewer_level AS (
    SELECT viewer_id,
           SUM(sessions) / COUNT(*) AS sessions_per_active_month
    FROM viewer_month
    GROUP BY viewer_id
),
segmented AS (
    SELECT viewer_id,
           CASE WHEN sessions_per_active_month < 2.5 THEN 'Casual'
                WHEN sessions_per_active_month < 5.5 THEN 'Regular'
                ELSE 'Binge'
           END AS segment
    FROM viewer_level
)
SELECT COALESCE(sg.segment, 'No viewing')                          AS segment_name,
       COUNT(*)                                                    AS active_subscribers,
       SUM(s.monthly_price)                                        AS mrr,
       ROUND(100 * SUM(s.monthly_price)
             / SUM(SUM(s.monthly_price)) OVER (), 1)               AS pct_of_mrr,
       ROUND(AVG(s.monthly_price), 2)                              AS avg_price_paid
FROM subscriptions s
LEFT JOIN segmented sg ON s.viewer_id = sg.viewer_id
WHERE s.subscription_status = 'Active'
GROUP BY COALESCE(sg.segment, 'No viewing')
ORDER BY mrr DESC;

-- Q36. Current MRR by viewer country, ranked
SELECT v.country,
       COUNT(*)                                                    AS active_subscribers,
       SUM(s.monthly_price)                                        AS mrr,
       ROUND(100 * SUM(s.monthly_price)
             / SUM(SUM(s.monthly_price)) OVER (), 1)               AS pct_of_mrr,
       RANK() OVER (ORDER BY SUM(s.monthly_price) DESC)            AS mrr_rank
FROM subscriptions s
INNER JOIN viewers v ON s.viewer_id = v.viewer_id
WHERE s.subscription_status = 'Active'
GROUP BY v.country
ORDER BY mrr_rank;

-- Q37. Current MRR by age group
SELECT v.age_group,
       COUNT(*)                                                    AS active_subscribers,
       SUM(s.monthly_price)                                        AS mrr,
       ROUND(100 * SUM(s.monthly_price)
             / SUM(SUM(s.monthly_price)) OVER (), 1)               AS pct_of_mrr
FROM subscriptions s
INNER JOIN viewers v ON s.viewer_id = v.viewer_id
WHERE s.subscription_status = 'Active'
GROUP BY v.age_group
ORDER BY v.age_group;