-- 05 Model: a star schema for Power BI. Small lookup tables around three fact tables.
CREATE OR REPLACE TABLE force_region AS SELECT * FROM (VALUES
 (1,'London'),(48,'London'),(3,'North West'),(4,'North West'),(5,'North West'),(6,'North West'),(7,'North West'),
 (10,'North East'),(11,'North East'),(17,'North East'),(12,'Yorkshire and Humber'),(13,'Yorkshire and Humber'),(14,'Yorkshire and Humber'),(16,'Yorkshire and Humber'),
 (20,'West Midlands'),(21,'West Midlands'),(22,'West Midlands'),(23,'West Midlands'),
 (30,'East Midlands'),(31,'East Midlands'),(32,'East Midlands'),(33,'East Midlands'),(34,'East Midlands'),
 (35,'East of England'),(36,'East of England'),(37,'East of England'),(40,'East of England'),(41,'East of England'),(42,'East of England'),
 (43,'South East'),(44,'South East'),(45,'South East'),(46,'South East'),(47,'South East'),
 (50,'South West'),(52,'South West'),(53,'South West'),(54,'South West'),(55,'South West'),
 (60,'Wales'),(61,'Wales'),(62,'Wales'),(63,'Wales')) t(police_force, region);

CREATE OR REPLACE TABLE dim_area AS
SELECT area_code,
       COALESCE(ANY_VALUE(t.local_authority_name), 'Unknown') AS area,
       CASE LEFT(area_code, 1) WHEN 'E' THEN 'England' WHEN 'S' THEN 'Scotland' WHEN 'W' THEN 'Wales' END AS nation,
       CASE WHEN LEFT(area_code, 1) = 'S' THEN 'Scotland' ELSE MODE(region) END AS region,
       ROUND(MEDIAN(latitude), 4) AS latitude, ROUND(MEDIAN(longitude), 4) AS longitude
FROM clean_collision c
LEFT JOIN (SELECT local_authority_code, MAX_BY(local_authority_name, year) AS local_authority_name FROM raw_traffic GROUP BY 1) t ON t.local_authority_code = c.area_code
LEFT JOIN force_region USING (police_force)
WHERE area_code IS NOT NULL GROUP BY area_code;


CREATE OR REPLACE TABLE dim_road AS
SELECT ROW_NUMBER() OVER (ORDER BY speed_limit, road_class, road_type, junction, urban_rural) AS road_key, *
FROM (SELECT DISTINCT speed_limit, road_class, road_type, junction, urban_rural FROM clean_collision);

CREATE OR REPLACE TABLE dim_conditions AS
SELECT ROW_NUMBER() OVER (ORDER BY light, weather, surface) AS conditions_key, *
FROM (SELECT DISTINCT light, weather, surface FROM clean_collision);

-- 10 km squares: enough detail to draw the shape of Great Britain
CREATE OR REPLACE TABLE dim_grid AS
SELECT ROW_NUMBER() OVER (ORDER BY gx, gy) AS grid_key, gx * 10 + 5 AS km_east, gy * 10 + 5 AS km_north
FROM (SELECT DISTINCT easting // 10000 AS gx, northing // 10000 AS gy FROM clean_collision WHERE easting IS NOT NULL);

CREATE OR REPLACE TABLE fact_collision AS
SELECT c.collision_id, c.crash_date, c.crash_hour, c.area_code, g.grid_key, r.road_key, k.conditions_key,
       c.severity, ROUND(c.adj_serious, 4) AS adj_serious, c.vehicles, c.casualties
FROM clean_collision c
JOIN dim_road r ON r.speed_limit IS NOT DISTINCT FROM c.speed_limit AND r.road_class = c.road_class AND r.road_type = c.road_type AND r.junction = c.junction AND r.urban_rural = c.urban_rural
JOIN dim_conditions k ON k.light = c.light AND k.weather = c.weather AND k.surface = c.surface
LEFT JOIN dim_grid g ON g.km_east = (c.easting // 10000) * 10 + 5 AND g.km_north = (c.northing // 10000) * 10 + 5;

CREATE OR REPLACE TABLE fact_casualty AS
SELECT c.collision_id, k.severity, k.casualty_class, k.road_user,
       CASE k.road_user WHEN 'Car or taxi occupant' THEN 'Car or taxi' WHEN 'Pedestrian' THEN 'Pedestrian' WHEN 'Motorcyclist' THEN 'Motorcycle' WHEN 'Cyclist' THEN 'Bicycle' ELSE 'Other' END AS road_group,
       k.sex, k.age_band, k.deprivation_decile, ROUND(k.adj_serious, 4) AS adj_serious
FROM clean_casualty k JOIN clean_collision c USING (collision_index);

CREATE OR REPLACE TABLE fact_vehicle AS
SELECT c.collision_id, v.vehicle_type, v.fuel, v.manoeuvre, COALESCE(v.driver_sex, 'Unknown') AS driver_sex,
       CASE WHEN driver_age IS NULL THEN 'Unknown' WHEN driver_age < 17 THEN '0-16' WHEN driver_age < 25 THEN '17-24' WHEN driver_age < 35 THEN '25-34'
            WHEN driver_age < 45 THEN '35-44' WHEN driver_age < 55 THEN '45-54' WHEN driver_age < 65 THEN '55-64' WHEN driver_age < 75 THEN '65-74' ELSE '75+' END AS driver_age_band,
       CASE WHEN vehicle_age IS NULL THEN 'Unknown' WHEN vehicle_age < 4 THEN '1. Under 4 years' WHEN vehicle_age < 8 THEN '2. 4 to 7 years' WHEN vehicle_age < 13 THEN '3. 8 to 12 years' ELSE '4. 13 years or more' END AS vehicle_age_band
FROM clean_vehicle v JOIN clean_collision c USING (collision_index);


-- One row per area and year. Crashes are counted here too, so a rate never mixes years where an area has no traffic figure
-- (Cumberland and Westmorland and Furness only have traffic figures from 2023).
CREATE OR REPLACE TABLE fact_traffic AS
SELECT t.local_authority_code AS area_code, MAKE_DATE(t.year::INT, 1, 1) AS traffic_date, ROUND(t.all_motor_vehicles::DOUBLE / 1e9, 5) AS billion_miles,
       COUNT(c.collision_id) AS area_crashes, COUNT(*) FILTER (c.severity = 1) AS area_fatal
FROM raw_traffic t LEFT JOIN fact_collision c ON c.area_code = t.local_authority_code AND YEAR(c.crash_date) = t.year::INT
WHERE t.year::INT BETWEEN 2021 AND 2025 AND t.local_authority_code IN (SELECT area_code FROM dim_area) GROUP BY ALL;

CREATE OR REPLACE TABLE dim_date AS
SELECT d::DATE AS date, YEAR(d) AS year, MONTH(d) AS month_number, STRFTIME(d, '%b') AS month_name, DATE_TRUNC('month', d)::DATE AS month_start,
       ISODOW(d) AS weekday_number, STRFTIME(d, '%a') AS weekday
FROM RANGE(DATE '2021-01-01', DATE '2026-01-01', INTERVAL 1 DAY) t(d);

-- Wales 20 mph: rolling 12-month crashes, where 100 = the 12 months before the change (to August 2023)
CREATE OR REPLACE TABLE wales_20mph AS
WITH m AS (
    SELECT DATE_TRUNC('month', crash_date)::DATE AS month_start, nation, CASE WHEN speed_limit <= 30 THEN '20 and 30 mph roads' ELSE 'Faster roads' END AS roads, COUNT(*) AS month_crashes
    FROM fact_collision JOIN dim_road USING (road_key) JOIN dim_area USING (area_code) WHERE nation IN ('Wales', 'England') GROUP BY ALL
), r AS (
    SELECT *, SUM(month_crashes) OVER w AS rolling_crashes, COUNT(*) OVER w AS months FROM m WINDOW w AS (PARTITION BY nation, roads ORDER BY month_start ROWS 11 PRECEDING))
SELECT month_start, nation, roads, month_crashes, rolling_crashes,
       ROUND(100.0 * rolling_crashes / MAX(rolling_crashes) FILTER (month_start = DATE '2023-08-01') OVER (PARTITION BY nation, roads), 1) AS crash_index
FROM r WHERE months = 12;
