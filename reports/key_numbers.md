# STREAMSCOPE KEY NUMBERS
Catalogue = REAL (Kaggle sample of 1,200 titles). Viewers, viewing, ratings and subscriptions = SIMULATED (seed 42). Prices are assumed USD.

## 1. Catalogue (REAL)
- Titles: 1,200; Movies 809 (67.4%), TV Shows 391 (32.6%)
- Top 5 production countries (first listed): United States 440, India 139, Unknown 115, United Kingdom 80, Canada 39
- Top 5 primary genres by number of titles: Dramas 251, Comedies 193, Documentaries 135, Kids & Family 132, Action & Adventure 117

## 2. Viewing (SIMULATED)
- Viewing records 98,201; viewers who watched 2,405 of 2,500 registered; sessions 53,364
- Watch hours 68,549; completion rate (>=95%) 63.8%; binge sessions 36.6% of sessions
- Average minutes per viewing record 41.9; sessions per viewer 22.2; watch hours per viewer 28.5
- Ratings 15,484; average 3.60; share rated 4 or 5: 55.2%

Movies vs TV Shows (watch hours, completion %, average rating):
              watch_hours  records  completion_pct  avg_rating
content_type                                                  
Movie             29159.2    26486            56.7         3.7
TV Show           39390.3    71715            66.4         3.6

Top 5 genres by watch hours (primary genre):
               watch_hours  pct_of_hours
genre_name                              
Dramas             12873.7          18.8
Anime Series       12068.1          17.6
Kids & Family       8368.3          12.2
British             7804.5          11.4
Comedies            4611.0           6.7

Top 5 genres by unique viewers:
                       unique_viewers
genre_name                           
Dramas                           1972
Kids & Family                    1720
Anime Series                     1646
Stand-Up & Talk Shows            1556
Comedies                         1453

Genres by average rating (30+ ratings only; differences are small and noisy):
                    ratings  avg_rating
genre_name                             
Classic                  51         4.0
Spanish-Language        154         4.0
Action & Adventure      826         3.9
Korean                  114         3.8
Romance                 429         3.8

Release period (titles, watch hours, watch hours per title):
                   titles  watch_hours  hours_per_title
release_period                                         
1. Before 2000         80       1940.2             24.3
2. 2000-2009          110       3233.9             29.4
3. 2010-2017          512      24516.9             47.9
4. 2018-2019          275      21767.4             79.2
5. 2020 and later     223      17091.1             76.6

Top 10 titles by watch hours:
                        watch_hours  viewers
title                                       
LAST HOPE                    2244.2      808
Mobile Suit Gundam UC        1662.1      607
Morphle                      1492.8      495
SHAMAN KING                  1220.3      489
Fate/EXTRA Last Encore       1135.9      513
Bard of Blood                 905.4      442
The Hunt                      816.0      403
Derek                         703.0      297
KENGAN ASHURA                 627.0      434
Great Pretender               569.9      303

Busiest 3 hours of the day (sessions):
            sessions
watch_hour          
21              7635
20              7121
22              5843

Watch hours share by device (%):
              pct
device_type      
Mobile       40.1
Smart TV     27.5
Tablet       17.4
Laptop       15.0

## 3. Viewer segments (SIMULATED; Casual <2.5, Regular 2.5-5.5, Binge >=5.5 sessions per active month)
         viewers  pct_viewers  pct_watch_hours  pct_binge_sessions  pct_cancelled
segment                                                                          
Casual      1171         48.7             13.1                14.7           50.4
Regular     1052         43.7             66.7                38.6           27.1
Binge        182          7.6             20.2                53.9           17.6

## 4. Retention (SIMULATED)
- Never watched 95; repeat viewers (2+ active months) 2,148 = 89.3% of those who watched
- Inactive viewers (no viewing in last 60 days, or never) 989 = 39.6% of registered viewers
- Average cohort retention (pooled over cohorts old enough): month 0: 63.5%, month 1: 81.9%, month 3: 72.1%, month 6: 60.7%, month 12: 44.9%
- Monthly active viewers: first month 42, peak 1286 in 2026-10, last month 1275

## 5. Subscriptions and revenue (SIMULATED, assumed USD prices)
- Final status per viewer: Active 1,524, Cancelled 976 (lifetime cancellation 39.0% of 2,500)
- Active at 2026-11 month-end 1,524; MRR $16,463.76; MRR per subscriber $10.80
- Peak MRR $16,503.67 in 2026-10; first month MRR $724.36
- Average monthly cancellation rate (2025-02 onward) 5.51%; highest 8.89% in 2025-03

Active subscribers by plan:
           subscribers     mrr  pct_subscribers  pct_mrr
plan_type                                               
Mobile             267  1065.3             17.5      6.5
Basic              473  3779.3             31.0     23.0
Standard           497  6456.0             32.6     39.2
Premium            287  5163.1             18.8     31.4

MRR by viewer segment:
               mrr  pct_mrr
segment                    
Regular     8183.3     49.7
Casual      6386.2     38.8
Binge       1603.5      9.7
No viewing   290.7      1.8

Top 3 countries by MRR:
                   mrr  pct_mrr
country                        
India           5008.5     30.4
United States   4239.1     25.7
United Kingdom  1479.6      9.0

First 3 and last 3 months of the subscription table:
         new_subscribers  cancelled_subscribers  active_subscribers      mrr
month                                                                       
2025-01               66                      2                  64    724.4
2025-02               74                      3                 135   1508.6
2025-03               97                     12                 220   2460.8
2026-09              133                     60                1486  16024.1
2026-10              113                     66                1533  16503.7
2026-11               57                     66                1524  16463.8
