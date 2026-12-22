-- 02_data_validation.sql
-- Re-checks data quality inside MySQL. Every problem_rows value should be 0.
USE OTT_management;

-- PART 1: row counts
SELECT 'genres' AS table_name, COUNT(*) AS row_count FROM genres
UNION ALL SELECT 'content', COUNT(*) FROM content
UNION ALL SELECT 'content_genres', COUNT(*) FROM content_genres
UNION ALL SELECT 'viewers', COUNT(*) FROM viewers
UNION ALL SELECT 'subscriptions', COUNT(*) FROM subscriptions
UNION ALL SELECT 'viewing_activity', COUNT(*) FROM viewing_activity
UNION ALL SELECT 'ratings', COUNT(*) FROM ratings;

-- PART 2: integrity and business-rule checks (all should return 0)
SELECT 'viewing_activity: viewer not found' AS check_name, COUNT(*) AS problem_rows
FROM viewing_activity va
LEFT JOIN viewers v ON va.viewer_id = v.viewer_id
WHERE v.viewer_id IS NULL

UNION ALL
SELECT 'viewing_activity: content not found', COUNT(*)
FROM viewing_activity va
LEFT JOIN content c ON va.content_id = c.content_id
WHERE c.content_id IS NULL

UNION ALL
SELECT 'ratings: viewer not found', COUNT(*)
FROM ratings r
LEFT JOIN viewers v ON r.viewer_id = v.viewer_id
WHERE v.viewer_id IS NULL

UNION ALL
SELECT 'ratings: content not found', COUNT(*)
FROM ratings r
LEFT JOIN content c ON r.content_id = c.content_id
WHERE c.content_id IS NULL

UNION ALL
SELECT 'subscriptions: viewer not found', COUNT(*)
FROM subscriptions s
LEFT JOIN viewers v ON s.viewer_id = v.viewer_id
WHERE v.viewer_id IS NULL

UNION ALL
SELECT 'content with no genre link', COUNT(*)
FROM content c
LEFT JOIN content_genres cg ON c.content_id = cg.content_id
WHERE cg.content_id IS NULL

UNION ALL
SELECT 'watch time longer than the title', COUNT(*)
FROM viewing_activity
WHERE watch_duration_minutes > content_duration_minutes

UNION ALL
SELECT 'completion outside 0-100', COUNT(*)
FROM viewing_activity
WHERE completion_percentage < 0 OR completion_percentage > 100

UNION ALL
SELECT 'subscription ends before it starts', COUNT(*)
FROM subscriptions
WHERE subscription_end_date IS NOT NULL
  AND subscription_end_date < subscription_start_date

UNION ALL
SELECT 'Active subscription with an end date', COUNT(*)
FROM subscriptions
WHERE subscription_status = 'Active' AND subscription_end_date IS NOT NULL

UNION ALL
SELECT 'viewers with more than one Active subscription', COUNT(*)
FROM (
    SELECT viewer_id
    FROM subscriptions
    WHERE subscription_status = 'Active'
    GROUP BY viewer_id
    HAVING COUNT(*) > 1
) AS multi_active

UNION ALL
SELECT 'viewing before registration date', COUNT(*)
FROM viewing_activity va
JOIN viewers v ON va.viewer_id = v.viewer_id
WHERE va.watch_date < v.registration_date

UNION ALL
SELECT 'rating without a >=50% viewing', COUNT(*)
FROM ratings r
WHERE NOT EXISTS (
    SELECT 1
    FROM viewing_activity va
    WHERE va.viewer_id = r.viewer_id
      AND va.content_id = r.content_id
      AND va.completion_percentage >= 50
);