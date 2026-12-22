-- 03_content_analysis.sql
-- Content intelligence queries. Real catalogue data (content) + SIMULATED viewing/ratings.
USE OTT_management;

-- ==================== BEGINNER LEVEL ====================

-- Q1. How many titles are Movies and how many are TV Shows?
SELECT content_type,
       COUNT(*) AS total_titles
FROM content
GROUP BY content_type
ORDER BY total_titles DESC;

-- Q2. Which Indian titles were released in 2020 or later, newest first?
SELECT title, content_type, release_year, maturity_rating
FROM content
WHERE country = 'India'
  AND release_year >= 2020
ORDER BY release_year DESC, title ASC;

-- Q3. Which countries appear in the catalogue, and how many are there?
SELECT DISTINCT country
FROM content
ORDER BY country;

SELECT COUNT(DISTINCT country) AS number_of_countries
FROM content;

-- Q4. Which 10 countries produce the most titles?
SELECT country,
       COUNT(*) AS total_titles
FROM content
GROUP BY country
ORDER BY total_titles DESC
LIMIT 10;

-- Q5. How are viewer ratings distributed, and what is the average rating?
SELECT rating,
       COUNT(*) AS number_of_ratings
FROM ratings
GROUP BY rating
ORDER BY rating;

SELECT COUNT(*)              AS total_ratings,
       ROUND(AVG(rating), 2) AS average_rating
FROM ratings;
-- ==================== INTERMEDIATE LEVEL ====================
-- Rule used in every genre query below: genre = the title's PRIMARY genre
-- (content.genre_id). This gives each title exactly one genre, so nothing is double counted.

-- Q15. Which genres attract the most viewers and watch hours?
SELECT g.genre_name,
       COUNT(DISTINCT va.viewer_id)               AS unique_viewers,
       COUNT(DISTINCT va.session_id)              AS sessions,
       ROUND(SUM(va.watch_duration_minutes) / 60) AS watch_hours
FROM viewing_activity va
INNER JOIN content c ON va.content_id = c.content_id
INNER JOIN genres  g ON c.genre_id   = g.genre_id
GROUP BY g.genre_id, g.genre_name
ORDER BY watch_hours DESC;

-- Q16. Which genres have the highest engagement? (genres with 500+ viewing records only)
SELECT g.genre_name,
       COUNT(*)                                   AS viewing_records,
       ROUND(AVG(va.watch_duration_minutes), 1)   AS avg_minutes_per_record,
       ROUND(100 * SUM(CASE WHEN va.completion_percentage >= 95 THEN 1 ELSE 0 END)
             / COUNT(*), 1)                       AS completion_rate_pct
FROM viewing_activity va
INNER JOIN content c ON va.content_id = c.content_id
INNER JOIN genres  g ON c.genre_id   = g.genre_id
GROUP BY g.genre_id, g.genre_name
HAVING COUNT(*) >= 500
ORDER BY completion_rate_pct DESC;

-- Q17. Which genres receive the highest average ratings? (30+ ratings only)
SELECT g.genre_name,
       COUNT(*)                AS number_of_ratings,
       ROUND(AVG(r.rating), 2) AS avg_rating
FROM ratings r
INNER JOIN content c ON r.content_id = c.content_id
INNER JOIN genres  g ON c.genre_id   = g.genre_id
GROUP BY g.genre_id, g.genre_name
HAVING COUNT(*) >= 30
ORDER BY avg_rating DESC, number_of_ratings DESC;

-- Q18. Which 10 titles have the best average rating? (10+ ratings only)
SELECT c.title,
       c.content_type,
       COUNT(*)                AS number_of_ratings,
       ROUND(AVG(r.rating), 2) AS avg_rating
FROM ratings r
INNER JOIN content c ON r.content_id = c.content_id
GROUP BY c.content_id, c.title, c.content_type
HAVING COUNT(*) >= 10
ORDER BY avg_rating DESC, number_of_ratings DESC
LIMIT 10;

-- Q19. How does release year relate to popularity?
-- LEFT JOIN keeps titles that nobody watched, so "titles" is the true catalogue size.
SELECT CASE WHEN c.release_year < 2000 THEN '1. Before 2000'
            WHEN c.release_year < 2010 THEN '2. 2000-2009'
            WHEN c.release_year < 2018 THEN '3. 2010-2017'
            WHEN c.release_year < 2020 THEN '4. 2018-2019'
            ELSE                            '5. 2020 and later'
       END                                                          AS release_period,
       COUNT(DISTINCT c.content_id)                                 AS titles,
       ROUND(COALESCE(SUM(va.watch_duration_minutes), 0) / 60)      AS watch_hours,
       ROUND(COALESCE(SUM(va.watch_duration_minutes), 0) / 60
             / COUNT(DISTINCT c.content_id), 1)                     AS watch_hours_per_title
FROM content c
LEFT JOIN viewing_activity va ON c.content_id = va.content_id
GROUP BY release_period
ORDER BY release_period;

-- Q20. Which titles were never watched?
SELECT c.content_id, c.title, c.content_type, c.release_year
FROM content c
LEFT JOIN viewing_activity va ON c.content_id = va.content_id
WHERE va.viewing_id IS NULL
ORDER BY c.title;

-- Q21. THE JOIN INFLATION TRAP: same total, two methods
SELECT 'Correct: viewing_activity only' AS method,
       ROUND(SUM(watch_duration_minutes) / 60) AS total_watch_hours
FROM viewing_activity
UNION ALL
SELECT 'WRONG: joined through content_genres',
       ROUND(SUM(va.watch_duration_minutes) / 60)
FROM viewing_activity va
INNER JOIN content_genres cg ON va.content_id = cg.content_id;

-- Q22. How many titles beat the average title on watch hours, by content type?
SELECT c.content_type,
       COUNT(*) AS titles_above_average
FROM content c
INNER JOIN (
    SELECT content_id, SUM(watch_duration_minutes) / 60 AS watch_hours
    FROM viewing_activity
    GROUP BY content_id
) t ON c.content_id = t.content_id
WHERE t.watch_hours > (
    SELECT AVG(h.watch_hours)
    FROM (
        SELECT SUM(watch_duration_minutes) / 60 AS watch_hours
        FROM viewing_activity
        GROUP BY content_id
    ) h
)
GROUP BY c.content_type;