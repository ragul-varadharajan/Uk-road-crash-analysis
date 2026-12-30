-- 06 Analysis. Each block starts with the question it answers. "Deadly" = fatal crashes per 1,000 crashes.

-- Q1. Is it getting safer? Serious injuries use DfT's adjusted figures, because police changed how they record severity.
SELECT YEAR(crash_date) AS year, COUNT(*) AS crashes, COUNT(*) FILTER (severity = 1) AS fatal_crashes, ROUND(SUM(adj_serious)) AS serious_crashes_adjusted,
       ROUND(1000.0 * COUNT(*) FILTER (severity = 1) / COUNT(*), 1) AS fatal_per_1000,
       ROUND(100.0 * COUNT(*) / LAG(COUNT(*)) OVER (ORDER BY YEAR(crash_date)) - 100, 1) AS pct_change
FROM fact_collision GROUP BY 1 ORDER BY 1;

-- Q2. Which hours are busiest, and which are deadliest?
WITH h AS (SELECT crash_hour, COUNT(*) AS crashes, 1000.0 * AVG((severity = 1)::INT) AS fatal_per_1000 FROM fact_collision GROUP BY 1)
SELECT crash_hour, crashes, ROUND(fatal_per_1000, 1) AS fatal_per_1000,
       RANK() OVER (ORDER BY crashes DESC) AS busiest_rank, RANK() OVER (ORDER BY fatal_per_1000 DESC) AS deadliest_rank
FROM h ORDER BY crash_hour;

-- Q3. How does the speed limit change the picture, in towns and in the countryside?
SELECT speed_limit, urban_rural, COUNT(*) AS crashes, COUNT(*) FILTER (severity = 1) AS fatal_crashes,
       ROUND(1000.0 * AVG((severity = 1)::INT), 1) AS fatal_per_1000,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_crashes,
       ROUND(100.0 * COUNT(*) FILTER (severity = 1) / SUM(COUNT(*) FILTER (severity = 1)) OVER (), 1) AS pct_of_fatal
FROM fact_collision JOIN dim_road USING (road_key) GROUP BY 1, 2 ORDER BY 1, 2;

-- Q4. Does lighting matter on fast roads, comparing like with like?
SELECT CASE WHEN speed_limit >= 60 THEN '60 or 70 mph' WHEN speed_limit >= 40 THEN '40 or 50 mph' ELSE '20 or 30 mph' END AS speed_group,
       light, COUNT(*) AS crashes, ROUND(1000.0 * AVG((severity = 1)::INT), 1) AS fatal_per_1000
FROM fact_collision JOIN dim_road USING (road_key) JOIN dim_conditions USING (conditions_key)
WHERE light <> 'Dark, lighting unknown' GROUP BY 1, 2 ORDER BY 1, 4 DESC;

-- Q5. Who dies? Share of casualties against share of deaths.
SELECT road_user, COUNT(*) AS casualties, COUNT(*) FILTER (severity = 1) AS deaths,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_casualties,
       ROUND(100.0 * COUNT(*) FILTER (severity = 1) / SUM(COUNT(*) FILTER (severity = 1)) OVER (), 1) AS pct_of_deaths
FROM fact_casualty GROUP BY 1 ORDER BY deaths DESC;

-- Q6. Age and sex of the people killed
SELECT age_band, COUNT(*) FILTER (severity = 1 AND sex = 'Male') AS men_killed, COUNT(*) FILTER (severity = 1 AND sex = 'Female') AS women_killed,
       ROUND(1000.0 * AVG((severity = 1)::INT), 1) AS deaths_per_1000_casualties
FROM fact_casualty GROUP BY 1 ORDER BY 1;

-- Q7. Are people from poorer areas hurt more? Each tenth holds about the same number of neighbourhoods.
-- England only: home area is missing for about half of casualties in Wales.
SELECT k.deprivation_decile, COUNT(*) AS casualties, COUNT(*) FILTER (road_user = 'Pedestrian') AS pedestrians,
       COUNT(*) FILTER (k.severity = 1) AS deaths, ROUND(COUNT(*) * 1.0 / LAST_VALUE(COUNT(*)) OVER (ORDER BY k.deprivation_decile ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING), 2) AS times_least_deprived
FROM fact_casualty k JOIN fact_collision c USING (collision_id)
WHERE c.area_code LIKE 'E%' AND k.deprivation_decile IS NOT NULL GROUP BY 1 ORDER BY 1;

-- Q8. Where is the risk highest once traffic is counted? 2023 to 2025, areas with at least 2 billion vehicle miles.
WITH miles AS (SELECT area_code, SUM(billion_miles) AS miles FROM fact_traffic WHERE YEAR(traffic_date) >= 2023 GROUP BY 1),
     hurt AS (SELECT area_code, COUNT(*) AS crashes, COUNT(*) FILTER (severity = 1) AS fatal FROM fact_collision WHERE YEAR(crash_date) >= 2023 GROUP BY 1)
SELECT area, region, crashes, fatal, ROUND(miles, 1) AS billion_miles, ROUND(crashes / miles) AS crashes_per_billion_miles, ROUND(fatal / miles, 1) AS fatal_per_billion_miles,
       RANK() OVER (ORDER BY fatal / miles DESC) AS fatal_rank, RANK() OVER (PARTITION BY region ORDER BY fatal / miles DESC) AS rank_in_region
FROM hurt JOIN miles USING (area_code) JOIN dim_area USING (area_code) WHERE miles >= 2 QUALIFY fatal_rank <= 15 ORDER BY fatal_rank;

-- Q9. Did crashes fall in Wales after the default 20 mph limit (17 September 2023)? England is the comparison.
-- 20 and 30 mph roads are added together, because many roads moved from one to the other.
WITH periods AS (
    SELECT nation, CASE WHEN speed_limit <= 30 THEN '20 and 30 mph roads' ELSE 'Faster roads' END AS roads,
           CASE WHEN crash_date < DATE '2023-09-17' THEN 'before' WHEN crash_date < DATE '2024-09-17' THEN 'year_1' ELSE 'year_2' END AS period
    FROM fact_collision JOIN dim_road USING (road_key) JOIN dim_area USING (area_code)
    WHERE crash_date >= DATE '2022-09-17' AND crash_date < DATE '2025-09-17' AND nation IN ('Wales', 'England')
), counts AS (
    SELECT nation, roads, COUNT(*) FILTER (period = 'before') AS year_before, COUNT(*) FILTER (period = 'year_1') AS year_1, COUNT(*) FILTER (period = 'year_2') AS year_2
    FROM periods GROUP BY 1, 2)
SELECT *, ROUND(100.0 * year_1 / year_before - 100, 1) AS year_1_change_pct, ROUND(100.0 * year_2 / year_before - 100, 1) AS year_2_change_pct
FROM counts ORDER BY roads, nation DESC;

-- Q10. How sure is the Wales result? Year 1 change in Wales divided by the change in England, with a 95% range.
WITH n AS (
    SELECT COUNT(*) FILTER (nation = 'Wales' AND crash_date < DATE '2023-09-17') AS w0, COUNT(*) FILTER (nation = 'Wales' AND crash_date >= DATE '2023-09-17') AS w1,
           COUNT(*) FILTER (nation = 'England' AND crash_date < DATE '2023-09-17') AS e0, COUNT(*) FILTER (nation = 'England' AND crash_date >= DATE '2023-09-17') AS e1
    FROM fact_collision JOIN dim_road USING (road_key) JOIN dim_area USING (area_code)
    WHERE speed_limit <= 30 AND crash_date >= DATE '2022-09-17' AND crash_date < DATE '2024-09-17'
), r AS (SELECT (w1 / w0) / (e1 / e0) AS ratio, SQRT(1 / w0 + 1 / w1 + 1 / e0 + 1 / e1) AS se FROM n)
SELECT ROUND(100 * ratio - 100, 1) AS extra_change_pct, ROUND(100 * ratio * EXP(-1.96 * se) - 100, 1) AS low, ROUND(100 * ratio * EXP(1.96 * se) - 100, 1) AS high FROM r;

-- Q11. Rolling 12-month deaths, to see past the seasons
WITH m AS (SELECT DATE_TRUNC('month', c.crash_date)::DATE AS month, COUNT(*) FILTER (k.severity = 1) AS deaths FROM fact_casualty k JOIN fact_collision c USING (collision_id) GROUP BY 1)
SELECT month, deaths, SUM(deaths) OVER (ORDER BY month ROWS 11 PRECEDING) AS deaths_last_12_months FROM m QUALIFY ROW_NUMBER() OVER (ORDER BY month) >= 12 ORDER BY month DESC LIMIT 6;
