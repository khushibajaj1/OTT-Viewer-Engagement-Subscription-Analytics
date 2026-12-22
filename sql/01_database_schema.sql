-- 01_database_schema.sql
-- OTT_managemennt database schema.
-- content, genres, content_genres: from the REAL public Netflix catalogue (Kaggle).
-- viewers, subscriptions, viewing_activity, ratings: SIMULATED data.

CREATE DATABASE IF NOT EXISTS OTT_managemennt
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE OTT_managemennt;

-- Drop tables in reverse dependency order so this script can be re-run safely
SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS ratings;
DROP TABLE IF EXISTS viewing_activity;
DROP TABLE IF EXISTS subscriptions;
DROP TABLE IF EXISTS viewers;
DROP TABLE IF EXISTS content_genres;
DROP TABLE IF EXISTS content;
DROP TABLE IF EXISTS genres;
SET FOREIGN_KEY_CHECKS = 1;

-- 1. genres: one row per genre
CREATE TABLE genres (
    genre_id    INT          NOT NULL,
    genre_name  VARCHAR(60)  NOT NULL,
    PRIMARY KEY (genre_id),
    UNIQUE KEY uq_genre_name (genre_name)
);

-- 2. content: one row per title (primary genre stored here)
CREATE TABLE content (
    content_id        INT           NOT NULL,
    source_show_id    VARCHAR(10)   NULL,
    title             VARCHAR(255)  NOT NULL,
    content_type      VARCHAR(10)   NOT NULL,
    genre_id          INT           NOT NULL,
    release_year      SMALLINT      NOT NULL,
    country           VARCHAR(100)  NOT NULL,
    maturity_rating   VARCHAR(20)   NOT NULL,
    duration_minutes  INT           NULL,      -- movies only
    seasons           INT           NULL,      -- TV shows only
    PRIMARY KEY (content_id),
    CONSTRAINT fk_content_genre FOREIGN KEY (genre_id) REFERENCES genres (genre_id),
    CONSTRAINT chk_content_type CHECK (content_type IN ('Movie', 'TV Show'))
);

-- 3. content_genres: bridge table (a title can have several genres)
CREATE TABLE content_genres (
    content_id  INT      NOT NULL,
    genre_id    INT      NOT NULL,
    is_primary  TINYINT  NOT NULL,
    PRIMARY KEY (content_id, genre_id),
    CONSTRAINT fk_cg_content FOREIGN KEY (content_id) REFERENCES content (content_id),
    CONSTRAINT fk_cg_genre   FOREIGN KEY (genre_id)   REFERENCES genres (genre_id)
);

-- 4. viewers: one row per viewer (SIMULATED)
CREATE TABLE viewers (
    viewer_id          INT          NOT NULL,
    age_group          VARCHAR(10)  NOT NULL,
    country            VARCHAR(60)  NOT NULL,
    registration_date  DATE         NOT NULL,
    subscription_plan  VARCHAR(20)  NOT NULL,   -- latest plan
    PRIMARY KEY (viewer_id)
);

-- 5. subscriptions: one row per subscription period (SIMULATED)
CREATE TABLE subscriptions (
    subscription_id          INT           NOT NULL,
    viewer_id                INT           NOT NULL,
    plan_type                VARCHAR(20)   NOT NULL,
    monthly_price            DECIMAL(5,2)  NOT NULL,
    subscription_start_date  DATE          NOT NULL,
    subscription_end_date    DATE          NULL,     -- NULL = still subscribed
    subscription_status      VARCHAR(10)   NOT NULL, -- Active / Cancelled / Switched
    PRIMARY KEY (subscription_id),
    CONSTRAINT fk_sub_viewer FOREIGN KEY (viewer_id) REFERENCES viewers (viewer_id),
    CONSTRAINT chk_sub_status CHECK (subscription_status IN ('Active', 'Cancelled', 'Switched'))
);

-- 6. viewing_activity: one row per title or episode watched (SIMULATED)
CREATE TABLE viewing_activity (
    viewing_id                INT           NOT NULL,
    viewer_id                 INT           NOT NULL,
    content_id                INT           NOT NULL,
    watch_date                DATE          NOT NULL,
    watch_hour                TINYINT       NOT NULL,
    watch_duration_minutes    DECIMAL(6,1)  NOT NULL,
    content_duration_minutes  INT           NOT NULL,
    completion_percentage     DECIMAL(4,1)  NOT NULL,
    device_type               VARCHAR(20)   NOT NULL,
    session_id                INT           NOT NULL,
    PRIMARY KEY (viewing_id),
    KEY idx_va_watch_date (watch_date),
    KEY idx_va_session (session_id),
    CONSTRAINT fk_va_viewer  FOREIGN KEY (viewer_id)  REFERENCES viewers (viewer_id),
    CONSTRAINT fk_va_content FOREIGN KEY (content_id) REFERENCES content (content_id),
    CONSTRAINT chk_va_hour CHECK (watch_hour BETWEEN 0 AND 23)
);

-- 7. ratings: one rating per viewer per title (SIMULATED)
CREATE TABLE ratings (
    rating_id    INT      NOT NULL,
    viewer_id    INT      NOT NULL,
    content_id   INT      NOT NULL,
    rating       TINYINT  NOT NULL,
    rating_date  DATE     NOT NULL,
    PRIMARY KEY (rating_id),
    UNIQUE KEY uq_rating_viewer_content (viewer_id, content_id),
    CONSTRAINT fk_rating_viewer  FOREIGN KEY (viewer_id)  REFERENCES viewers (viewer_id),
    CONSTRAINT fk_rating_content FOREIGN KEY (content_id) REFERENCES content (content_id),
    CONSTRAINT chk_rating_range CHECK (rating BETWEEN 1 AND 5)
);