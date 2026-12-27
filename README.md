# OTT Platform & Viewer Engagement Intelligence

An end-to-end business intelligence project for a fictional streaming platform. It covers content performance, viewer behaviour, retention and subscription revenue, using **Python, MySQL, Power BI and Tableau**.

> **Data notice.** Only the title catalogue is real (a random sample of the public Netflix catalogue on Kaggle). Every viewer, viewing, rating and subscription record is **simulated** by `python/data_generator.py` with a fixed random seed (42). Nothing in this repository is real Netflix or real-platform usage data, and no viewing, rating or revenue pattern below should be read as a finding about real audiences. Prices are assumed values in USD.

---

## 1. Business problem

Management wants to understand:

- **Content:** which genres, titles and content types perform best
- **Viewer behaviour:** how much people watch, when, on which devices, and who binges
- **Retention:** how many viewers return, and how engagement changes over time
- **Subscriptions:** how many subscribers are active or cancelled, monthly recurring revenue (MRR), plan mix and cancellation rate

This project plays the role of the data analyst answering those questions with SQL, Python and two BI tools.

## 2. Data sources

| Tables | Source | Real or simulated |
|---|---|---|
| `content`, `genres`, `content_genres` | [Netflix Movies and TV Shows](https://www.kaggle.com/datasets/shivamb/netflix-shows) on Kaggle (author: shivamb). A random sample of 1,200 titles, seed 42. | **Real** |
| `viewers`, `subscriptions`, `viewing_activity`, `ratings` | Generated in Python (`python/data_generator.py`) | **Simulated** |

### Size of the simulated dataset

| Table | Rows |
|---|---|
| `content` | 1,200 |
| `viewers` | 2,500 |
| `subscriptions` | one row per subscription period (plan switches create extra rows) |
| `viewing_activity` | 98,201 |
| `ratings` | 15,484 |

The simulated period runs from **2025-01-01 to 2026-11-30**.

## 3. Architecture

```
Kaggle Netflix CSV (real catalogue)
        |
        v
   PYTHON: clean, sample, simulate viewers/viewing/ratings/subscriptions, validate, analyse
        |
        v
   CSV files (data/processed)
        |
        v
   MYSQL (database OTT_management): tables with primary and foreign keys, 37 analytical queries
        |
        v
   STAR-SCHEMA CSVs (data/powerbi)
        |
        +--> POWER BI: 4-page report, DAX measures
        +--> TABLEAU PUBLIC: 2 dashboards
```

## 4. Tools

Python (pandas, NumPy, Matplotlib, Seaborn), MySQL 8 and MySQL Workbench, Power BI Desktop, Tableau Public, Visual Studio Code, Jupyter notebooks.

## 5. Project structure

```
data/
  raw/          original Kaggle file (not committed)
  processed/    7 clean tables used by MySQL and the notebooks
  synthetic/    simulated tables as generated, plus SYNTHETIC_DATA_NOTICE.txt
  powerbi/      star-schema CSVs used by Power BI and Tableau
notebooks/      01_data_generation ... 05_retention_analysis
python/         prepare_content.py, data_generator.py, data_cleaning.py, analysis.py,
                load_to_mysql.py, export_powerbi.py, final_summary.py, plot_style.py
sql/            01_database_schema ... 06_subscription_analysis
powerbi/        Power BI report (.pbix)
reports/        data_quality_report.txt, key_numbers.md
screenshots/    dashboard images
requirements.txt
README.md
```

## 6. Data model

**Relational model (MySQL).** Seven tables. `content.genre_id` holds each title's primary genre. `content_genres` is a bridge table because a title can belong to several genres.

**Star schema (Power BI and Tableau).**

| Type | Tables |
|---|---|
| Dimensions | `dim_date`, `dim_content`, `dim_viewer` (includes viewer segment and final subscription status), `dim_plan`, `dim_device` |
| Facts | `fact_viewing`, `fact_ratings`, `fact_subscription_months` (one row per active subscription per month-end), `fact_subscription_events` (New and Cancelled events) |
| Standalone | `cohort_retention` (used for the retention heatmap) |

**Join inflation.** Counting watch time through the many-to-many `content_genres` table inflated the total 2.2 times (152,300 hours instead of 68,549). That is why every genre analysis uses each title's primary genre only. SQL query Q21 demonstrates this.

## 7. Data dictionary

**content** (real): `content_id` (PK), `source_show_id`, `title`, `content_type` (Movie / TV Show), `genre_id` (FK), `release_year`, `country` (first listed), `maturity_rating`, `duration_minutes` (movies), `seasons` (TV shows)

**genres** (real): `genre_id` (PK), `genre_name`

**content_genres** (real): `content_id`, `genre_id`, `is_primary`

**viewers** (simulated): `viewer_id` (PK), `age_group`, `country`, `registration_date`, `subscription_plan` (latest plan)

**subscriptions** (simulated): `subscription_id` (PK), `viewer_id` (FK), `plan_type`, `monthly_price`, `subscription_start_date`, `subscription_end_date` (empty = still subscribed), `subscription_status` (Active / Cancelled / Switched)

**viewing_activity** (simulated): `viewing_id` (PK), `viewer_id` (FK), `content_id` (FK), `watch_date`, `watch_hour`, `watch_duration_minutes`, `content_duration_minutes`, `completion_percentage`, `device_type`, `session_id`

**ratings** (simulated): `rating_id` (PK), `viewer_id` (FK), `content_id` (FK), `rating` (1 to 5), `rating_date`

## 8. Metric definitions

The same definitions are used in SQL, Python, Power BI and Tableau.

| Metric | Definition |
|---|---|
| Watch hours | Sum of `watch_duration_minutes` / 60 |
| Completion rate | Viewing records with `completion_percentage` >= 95, divided by all viewing records |
| Session | One `session_id`: one sitting on one title |
| Binge session | A session with 2 or more viewing records (several episodes in one sitting) |
| Monthly active viewers | Distinct viewers with at least one viewing record in the month |
| Repeat viewer | A viewer who watched in 2 or more different calendar months |
| Inactive viewer | Never watched, or no viewing in the 60 days before 2026-11-30 |
| Viewer segment | Sessions per active month: under 2.5 = Casual, 2.5 to under 5.5 = Regular, 5.5 or more = Binge (thresholds are an analyst choice) |
| Active subscriber | A subscription that covers the month-end date |
| New subscriber | A viewer's first subscription, counted in the month it starts (plan switches excluded) |
| Cancelled subscriber | Status Cancelled, counted in the month of its end date (Switched is not a cancellation) |
| MRR | Sum of `monthly_price` of subscriptions active at month-end |
| Monthly cancellation rate | Cancellations in the month divided by active subscribers at the previous month-end |
| Lifetime cancellation rate | Viewers whose final subscription is Cancelled, divided by all viewers |
| Cohort retention | Percent of a registration-month cohort with any viewing N months after registering |

## 9. Assumptions

- **TV episode length** is assumed (25 to 60 minutes per show), because the catalogue has no episode data. One TV viewing record equals one episode.
- **Plan prices** are assumed and constant: Mobile 3.99, Basic 7.99, Standard 12.99, Premium 17.99 (USD). There are no discounts, free trials or taxes.
- **Viewer behaviour was designed.** Each simulated viewer has a hidden profile (casual, regular or binge) that drives how often they watch, whether they prefer TV shows, and how likely they are to cancel. Younger viewers skew heavier, an evening viewing peak is built in, newer titles get a popularity boost, and the Mobile plan only allows Mobile and Tablet devices. Many patterns below therefore reflect these rules rather than discoveries.
- **Genres** are analysed by each title's primary genre.
- **Country** in `content` is the first listed production country. "Unknown" means the catalogue had none.

## 10. Methodology

1. **Prepare the catalogue** (`prepare_content.py`): fix broken rows, standardise genres, split durations, sample 1,200 titles.
2. **Simulate viewer-side data** (`data_generator.py`) with fixed seed and rules that prevent impossible records (for example, viewing only inside a subscription period, and watch time never longer than the title).
3. **Validate** (`data_cleaning.py`): the Python check script found **0 issues** across duplicates, missing values, foreign keys, business rules and join inflation. `02_data_validation.sql` re-checks the same rules inside MySQL.
4. **Load into MySQL** (`load_to_mysql.py`) with primary and foreign keys and row-count verification.
5. **Analyse in SQL** (37 numbered queries across `03` to `06`): joins, `CASE WHEN`, subqueries, CTEs, window functions (`LAG`, `RANK`, `DENSE_RANK`, `ROW_NUMBER`), views, cohort retention, MRR and cancellation rate.
6. **Reproduce in pandas** (`analysis.py` and notebooks 02 to 05) and reconcile the headline numbers with SQL.
7. **Export a star schema** (`export_powerbi.py`) with built-in checks.
8. **Build dashboards** in Power BI (4 pages) and Tableau Public (2 dashboards).

### SQL files

| File | Contents |
|---|---|
| `01_database_schema.sql` | Database and 7 tables with keys and constraints |
| `02_data_validation.sql` | Row counts and 13 integrity and business-rule checks |
| `03_content_analysis.sql` | Q1 to Q5 (beginner), Q15 to Q22 (genres, ratings, release year, unwatched titles, join-inflation demo) |
| `04_viewer_analysis.sql` | Q6 to Q14: watch time, completion, hours of day, devices, top titles, binge sessions |
| `05_retention_analysis.sql` | Q23 to Q29: monthly active viewers, segments, cohort retention view, repeat and inactive viewers, ranking functions |
| `06_subscription_analysis.sql` | Q30 to Q37: active and cancelled subscribers, MRR, cancellation rate, plan mix, revenue by segment, country and age |

### Reconciliation across tools

| Metric | Value | Checked in |
|---|---|---|
| Viewing records | 98,201 | SQL, Python, Power BI |
| Viewers who watched | 2,405 | SQL, Python, Power BI, Tableau |
| Sessions | 53,364 | SQL, Python, Power BI |
| Watch hours | 68,549 | SQL, Python, Power BI, Tableau |
| Completion rate | 63.8% | SQL, Python, Power BI |
| Binge session rate | 36.6% | SQL, Python, Power BI, Tableau |
| Repeat viewers | 2,148 (89.3%) | SQL, Python, Power BI, Tableau |
| Segments (Casual / Regular / Binge) | 1,171 / 1,052 / 182 | SQL, Python, Power BI, Tableau |
| Active / cancelled subscribers, MRR | 1,524 / 976 / $16,463.76 | Python, Power BI |

## 11. Dashboards

### Power BI (4 pages)

Star-schema model, DAX measures for viewers, watch hours, completion, binge rate, repeat-viewer rate, monthly active viewers, active and cancelled subscribers, MRR and cancellation rate. Slicers for date, genre, content type, viewer country, release year, device, viewer segment and subscription plan; cross-filtering and drill-through to a title detail page.

| Page | Contents |
|---|---|
| 1. Executive overview | Titles, viewers, watch hours, rating, completion; monthly active viewers, hours over time, top titles, genres, Movies vs TV, viewer countries |
| 2. Content performance | Top titles, genre popularity, ratings by genre, content-type comparison, release-period and maturity-rating analysis |
| 3. Viewer engagement | Watch duration, completion, binge rate, hour-of-day activity, segments, devices, frequency |
| 4. Audience and subscriptions | Active and cancelled subscribers, MRR, plan mix, new vs cancelled, cancellation rate, retention curve, cohort heatmap |

![Power BI page 1](powerbi/Overview.png)
![Power BI page 2](powerbi/Content_Performance.png)
![Power BI page 3](powerbi/Viewer_engagement.png)
![Power BI page 4](powerbi/Audience and Subscription.png)

### Tableau Public (2 dashboards)

- [Content & Genre Intelligence](https://public.tableau.com/views/ContentandGenreIntelligence/ContentGenre): genre popularity, top titles (parameter-controlled), Movies vs TV, genre ratings, release-period trend, production-country map, maturity-group filter
- [Viewer Retention Intelligence](https://public.tableau.com/views/ViewerretentionIntelligence/ViewerRetention): monthly active viewers, cohort heatmap, viewing frequency, segments, binge behaviour, repeat viewers

![Tableau dashboard 1](tableau/Content&Genre.png)
![Tableau dashboard 2](tableau/Viewer Retention.png)

## 12. Key findings

Each finding is tagged. **[REAL]** comes from the public catalogue sample. **[SIMULATED]** comes from the generated viewer data, so it shows how the simulation behaves and what questions this analysis can answer, not what real audiences do.

### Catalogue

- **[REAL]** The 1,200-title sample is 67.4% movies (809) and 32.6% TV shows (391).
- **[REAL]** The United States is the most common production country with 440 titles (36.7%), followed by India (139) and the United Kingdom (80). 115 titles (9.6%) have no country listed.
- **[REAL]** By number of titles, the largest primary genres are Dramas (251), Comedies (193), Documentaries (135), Kids & Family (132) and Action & Adventure (117).

### Content performance

- **[SIMULATED]** Dramas, Anime Series, Kids & Family and British account for 60.0% of watch hours (18.8%, 17.6%, 12.2% and 11.4%). Genre popularity weights were random in the generator, so the ranking is not a real-world result.
- **[SIMULATED]** TV shows are 32.6% of the catalogue but 57.5% of watch hours (39,390 of 68,549), with a higher completion rate than movies (66.4% vs 56.7%). Binge viewers were built to favour TV shows.
- **[SIMULATED]** The 10 most-watched titles make up about 16.6% of all watch hours (computed from the top-10 table in `reports/key_numbers.md`). The top title, LAST HOPE, has 2,244 hours from 808 viewers.
- **[SIMULATED]** Titles released from 2018 onward average 77 to 79 watch hours each, versus 24 for titles before 2000. A recency boost was built in. The difference between 2018 to 2019 and 2020 onward is not meaningful.
- **[SIMULATED]** Average ratings by genre (30+ ratings) all sit between 3.64 and 3.98. The overall average is 3.60 and 55.2% of ratings are 4 or 5. Quality was assigned to titles, not genres, so genre gaps are mostly noise. No "best-rated genre" claim is made.

### Viewer behaviour

- **[SIMULATED]** 98,201 viewing records across 53,364 sessions produced 68,549 watch hours. The average viewer who watched had 22.2 sessions and 28.5 watch hours.
- **[SIMULATED]** 63.8% of viewing records were completed (95% or more), and 36.6% of sessions were binge sessions.
- **[SIMULATED]** Viewing peaks at 21:00, 20:00 and 22:00 (7,635, 7,121 and 5,843 sessions). The evening peak was built into the generator.
- **[SIMULATED]** Mobile accounts for 40.1% of watch hours, then Smart TV (27.5%), Tablet (17.4%) and Laptop (15.0%).

### Viewer segments

| Segment | Share of viewers | Share of watch hours | Binge-session share | Ever cancelled |
|---|---|---|---|---|
| Casual | 48.7% | 13.1% | 14.7% | 50.4% |
| Regular | 43.7% | 66.7% | 38.6% | 27.1% |
| Binge | 7.6% | 20.2% | 53.9% | 17.6% |

**[SIMULATED]** The 7.6% of viewers in the Binge segment generate 20.2% of watch hours. Cancellation falls steadily from Casual to Binge, as designed. "Ever cancelled" favours long-tenure viewers, so it is a comparison between segments and not an exact churn rate.

### Retention

- **[SIMULATED]** 2,148 viewers (89.3% of those who watched) were active in two or more months. 95 registered viewers never watched, and 989 viewers (39.6%) were inactive (no viewing in the last 60 days, or never).
- **[SIMULATED]** Average cohort retention is 63.5% in month 0, peaks at 81.9% in month 1, then falls to 72.1% (month 3), 60.7% (month 6) and 44.9% (month 12). Month 0 is below 100% because some viewers register late in the month.
- **[SIMULATED]** Monthly active viewers rose from 42 in January 2025 to a peak of 1,286 in October 2026. The growth comes mostly from new sign-ups, not deeper engagement.

### Subscriptions and revenue

- **[SIMULATED]** 1,524 subscribers are active and 976 have cancelled, a lifetime cancellation rate of 39.0%.
- **[SIMULATED]** MRR at the end of November 2026 is $16,463.76 ($10.80 per subscriber), after a peak of $16,503.67 in October 2026. It started at $724.36 in January 2025.
- **[SIMULATED]** The average monthly cancellation rate is 5.51%, highest at 8.89% in March 2025.
- **[SIMULATED]** Plan mix of active subscribers: Standard 32.6%, Basic 31.0%, Premium 18.8%, Mobile 17.5%. Premium brings 31.4% of MRR from 18.8% of subscribers, while Mobile brings 6.5% from 17.5%.
- **[SIMULATED]** By viewer segment, Regular viewers bring 49.7% of MRR, Casual 38.8% and Binge 9.7%. Subscribers who never watched contribute 1.8%.
- **[SIMULATED]** India (30.4%), the United States (25.7%) and the United Kingdom (9.0%) lead MRR by country. This mirrors the sign-up weights set in the generator.

## 13. Recommendations (hypothetical)

These are the actions an analyst would propose **if the same pattern appeared in real data**. They are hypotheses to test, with no impact claimed.

1. **Focus on retention in months 2 to 6.** Retention is highest after month 1, then declines. Test onboarding and re-engagement messages at that stage, and watch the cohort heatmap for improvement.
2. **Move Casual viewers toward series.** Half of Casual viewers cancelled, versus 17.6% of Binge viewers, and TV shows drive higher completion. Test recommending a first series to Casual viewers and compare cancellation.
3. **Revisit catalogue mix.** Movies are about two-thirds of the real catalogue sample, yet TV shows take most simulated watch time. If a real platform showed this, investment in series would be worth testing.
4. **Time releases for the evening.** Sessions peak around 20:00 to 22:00. A real platform could schedule releases and notifications just before the peak.
5. **Grow revenue per subscriber through plan upgrades.** Premium earns 31.4% of MRR from 18.8% of subscribers. Test offers that move Mobile and Basic subscribers up a plan.
6. **Do not rank genres by rating.** Differences are small and noisy. Collect more ratings per genre before acting on them.
7. **Replace the simulation with real logs.** The next step in a real setting is to run the same pipeline, metrics and dashboards on actual viewing and subscription data.

## 14. Limitations

- Viewer-side data is simulated, so findings describe the simulation's design.
- Genre and release-year effects were partly designed (genre weights, recency boost), and quality differences were set per title.
- Sign-ups stop about two weeks before the end of the period, so **November 2026 new-subscriber counts are understated**, and the month shows more cancellations than sign-ups.
- Revenue uses assumed prices with no discounts, free trials or taxes.
- The catalogue sample (1,200 of about 8,800 titles) is random, so its mix may differ slightly from the full dataset.
- Genre analysis uses the primary genre only.
- Cohort retention uses "any viewing in the month" as active, a simple definition.
- The Power BI file reads CSVs from a local folder. After downloading it, update the path in **Home > Transform data > Data source settings**.

## 15. How to reproduce

1. Install Python 3.11+, MySQL 8 with Workbench, Power BI Desktop and Tableau Public.
2. Create a virtual environment and run `pip install -r requirements.txt`.
3. Download `netflix_titles.csv` from Kaggle and place it in `data/raw/`.
4. Run, from the project root:
   ```
   python python\prepare_content.py
   python python\data_generator.py
   python python\data_cleaning.py
   ```
5. In MySQL Workbench, run `sql/01_database_schema.sql` to create the database `OTT_management`, then run `python python\load_to_mysql.py` and enter your MySQL password.
6. Run the SQL files `02` to `06` in order.
7. Run `python python\export_powerbi.py` to create the star-schema files in `data/powerbi/`.
8. Run `python python\final_summary.py` to regenerate `reports/key_numbers.md`.
9. Open the Power BI report and point its data source to `data/powerbi/`, or connect Tableau to the same CSV files.

All random choices use seed 42, so the data and every number above reproduce exactly.

## 16. Author

[YOUR NAME] | [LinkedIn] | [Email]
