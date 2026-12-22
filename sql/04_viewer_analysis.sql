-- 04_viewer_analysis.sql
-- Viewer behaviour queries. viewing_activity is SIMULATED data.
USE OTT_management;

-- Q6. Headline viewing KPIs
SELECT COUNT(*)                                        AS viewing_records,
       COUNT(DISTINCT viewer_id)                       AS viewers_who_watched,
       COUNT(DISTINCT session_id)                      AS total_sessions,
       ROUND(SUM(watch_duration_minutes) / 60, 0)      AS total_watch_hours,
       ROUND(AVG(watch_duration_minutes), 1)           AS avg_minutes_per_record,
       ROUND(AVG(completion_percentage), 1)            AS avg_completion_pct
FROM viewing_activity;

-- Q7. What share of started titles were completed?
SELECT COUNT(*) AS viewing_records,
       SUM(CASE WHEN completion_percentage >= 95 THEN 1 ELSE 0 END) AS completed_records,
       ROUND(100 * SUM(CASE WHEN completion_percentage >= 95 THEN 1 ELSE 0 END)
             / COUNT(*), 1) AS completion_rate_pct
FROM viewing_activity;

-- Q8. Is the completion rate different for Movies and TV Shows?
SELECT c.content_type,
       COUNT(*)                                   AS viewing_records,
       ROUND(SUM(va.watch_duration_minutes) / 60) AS watch_hours,
       ROUND(100 * SUM(CASE WHEN va.completion_percentage >= 95 THEN 1 ELSE 0 END)
             / COUNT(*), 1)                       AS completion_rate_pct
FROM viewing_activity va
INNER JOIN content c ON va.content_id = c.content_id
GROUP BY c.content_type
ORDER BY watch_hours DESC;

-- Q9. What are the most popular viewing hours?
SELECT watch_hour,
       COUNT(DISTINCT session_id)                 AS sessions,
       COUNT(*)                                   AS viewing_records,
       ROUND(SUM(watch_duration_minutes) / 60, 0) AS watch_hours
FROM viewing_activity
GROUP BY watch_hour
ORDER BY watch_hour;

-- Q10. How does viewing change month by month?
SELECT DATE_FORMAT(watch_date, '%Y-%m')           AS view_month,
       COUNT(DISTINCT viewer_id)                  AS active_viewers,
       COUNT(DISTINCT session_id)                 AS sessions,
       ROUND(SUM(watch_duration_minutes) / 60, 0) AS watch_hours
FROM viewing_activity
GROUP BY DATE_FORMAT(watch_date, '%Y-%m')
ORDER BY view_month;

-- Q11. Which 10 viewers watch most frequently?
SELECT viewer_id,
       COUNT(DISTINCT session_id)                 AS sessions,
       COUNT(DISTINCT watch_date)                 AS days_watched,
       ROUND(SUM(watch_duration_minutes) / 60, 1) AS watch_hours
FROM viewing_activity
GROUP BY viewer_id
ORDER BY sessions DESC, viewer_id
LIMIT 10;

-- Q12. Which devices do viewers use?
SELECT device_type,
       COUNT(*) AS viewing_records,
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM viewing_activity), 1) AS pct_of_records,
       ROUND(SUM(watch_duration_minutes) / 60, 0)                         AS watch_hours
FROM viewing_activity
GROUP BY device_type
ORDER BY viewing_records DESC;

-- Q13. Which 10 titles have the most watch hours?
SELECT c.content_id,
       c.title,
       c.content_type,
       COUNT(DISTINCT va.viewer_id)                 AS unique_viewers,
       ROUND(SUM(va.watch_duration_minutes) / 60, 1) AS watch_hours
FROM viewing_activity va
INNER JOIN content c ON va.content_id = c.content_id
GROUP BY c.content_id, c.title, c.content_type
ORDER BY watch_hours DESC
LIMIT 10;

-- Q14. What share of sessions are binge sessions (2+ episodes in one sitting)?
SELECT COUNT(*) AS total_sessions,
       SUM(CASE WHEN records_in_session >= 2 THEN 1 ELSE 0 END) AS binge_sessions,
       ROUND(100 * SUM(CASE WHEN records_in_session >= 2 THEN 1 ELSE 0 END)
             / COUNT(*), 1) AS binge_session_pct
FROM (
    SELECT session_id, COUNT(*) AS records_in_session
    FROM viewing_activity
    GROUP BY session_id
) AS session_sizes;