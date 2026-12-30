-- 03 Clean collisions: right types, real NULLs, two code systems merged, gaps filled only where there is evidence.

-- Step 1: types and NULLs. DfT changed some code lists in 2024, so the old and new columns are merged here.
CREATE OR REPLACE TABLE stg_collision AS
SELECT
    collision_index,
    STRPTIME(date, '%d/%m/%Y')::DATE                                AS crash_date,
    SPLIT_PART(time, ':', 1)::INT                                   AS crash_hour,
    STRPTIME(date || ' ' || time, '%d/%m/%Y %H:%M')                 AS crash_ts,
    police_force::INT                                               AS police_force,
    -- Barnsley and Sheffield were given new codes in 2025; go back to the codes used by the traffic data
    CASE local_authority_highway_current WHEN 'E08000038' THEN 'E08000016' WHEN 'E08000039' THEN 'E08000019'
         WHEN '-1' THEN NULL ELSE local_authority_highway_current END AS area_code,
    local_authority_ons_district                                    AS district_code,
    location_easting_osgr::INT                                      AS easting,
    location_northing_osgr::INT                                     AS northing,
    longitude::DOUBLE                                               AS longitude,
    latitude::DOUBLE                                                AS latitude,
    collision_severity::INT                                         AS severity,
    collision_adjusted_severity_serious::DOUBLE                     AS adj_serious,
    number_of_vehicles::INT                                         AS vehicles,
    number_of_casualties::INT                                       AS casualties,
    NULLIF(speed_limit::INT, -1)                                    AS speed_limit,
    CASE first_road_class WHEN '1' THEN 'Motorway' WHEN '2' THEN 'Motorway' WHEN '3' THEN 'A road'
         WHEN '4' THEN 'B road' WHEN '5' THEN 'C road' WHEN '6' THEN 'Unclassified' END AS road_class,
    CASE road_type WHEN '1' THEN 'Roundabout' WHEN '2' THEN 'One way street' WHEN '3' THEN 'Dual carriageway'
         WHEN '6' THEN 'Single carriageway' WHEN '7' THEN 'Slip road' END AS road_type,
    -- In the new list, 0 also hides roundabouts and slip roads, so road_type is used to pull them back out
    CASE WHEN junction_detail_historic IN ('1','2') THEN 'Roundabout'
         WHEN junction_detail_historic = '5' THEN 'Slip road'
         WHEN junction_detail_historic = '0' THEN 'Not at a junction'
         WHEN junction_detail = '13' THEN 'T or staggered'
         WHEN junction_detail = '16' THEN 'Crossroads'
         WHEN junction_detail = '17' THEN 'More than 4 arms'
         WHEN junction_detail = '18' THEN 'Private drive'
         WHEN junction_detail = '19' THEN 'Other junction'
         WHEN junction_detail = '0' AND road_type = '1' THEN 'Roundabout'
         WHEN junction_detail = '0' AND road_type = '7' THEN 'Slip road'
         WHEN junction_detail = '0' THEN 'Not at a junction' END     AS junction,
    CASE light_conditions WHEN '1' THEN 'Daylight' WHEN '4' THEN 'Dark, street lights on'
         WHEN '5' THEN 'Dark, no working lights' WHEN '6' THEN 'Dark, no working lights'
         WHEN '7' THEN 'Dark, lighting unknown' END                  AS light_raw,
    CASE WHEN weather_conditions IN ('1','4') THEN 'Fine' WHEN weather_conditions IN ('2','5') THEN 'Rain'
         WHEN weather_conditions IN ('3','6') THEN 'Snow' WHEN weather_conditions = '7' THEN 'Fog or mist'
         WHEN weather_conditions = '8' THEN 'Other' END              AS weather_raw,
    CASE road_surface_conditions WHEN '1' THEN 'Dry' WHEN '2' THEN 'Wet' WHEN '3' THEN 'Snow or ice'
         WHEN '4' THEN 'Snow or ice' WHEN '5' THEN 'Wet' END         AS surface_raw,
    CASE urban_or_rural_area WHEN '1' THEN 'Urban' WHEN '2' THEN 'Rural' END AS urban_rural
FROM raw_collision;

-- Step 2: look at other crashes handled by the same police force, on the same day, within 2 hours and 30 km.
-- If at least 3 of them recorded the weather and 80% or more agree, that is good evidence for the missing one.
CREATE OR REPLACE TABLE neighbour_votes AS
WITH pairs AS (
    SELECT a.collision_index, b.weather_raw, b.surface_raw
    FROM stg_collision a
    JOIN stg_collision b
      ON  a.police_force = b.police_force
      AND a.crash_date   = b.crash_date
      AND a.collision_index <> b.collision_index
      AND ABS(DATE_DIFF('minute', a.crash_ts, b.crash_ts)) <= 120
      AND (a.easting - b.easting) * 1.0 * (a.easting - b.easting)
        + (a.northing - b.northing) * 1.0 * (a.northing - b.northing) <= 30000.0 * 30000.0
),
weather AS (
    SELECT collision_index, weather_raw AS value, COUNT(*) AS votes,
           SUM(COUNT(*)) OVER (PARTITION BY collision_index) AS all_votes,
           ROW_NUMBER() OVER (PARTITION BY collision_index ORDER BY COUNT(*) DESC, weather_raw) AS rk
    FROM pairs WHERE weather_raw IS NOT NULL GROUP BY 1, 2
),
surface AS (
    SELECT collision_index, surface_raw AS value, COUNT(*) AS votes,
           SUM(COUNT(*)) OVER (PARTITION BY collision_index) AS all_votes,
           ROW_NUMBER() OVER (PARTITION BY collision_index ORDER BY COUNT(*) DESC, surface_raw) AS rk
    FROM pairs WHERE surface_raw IS NOT NULL GROUP BY 1, 2
)
SELECT c.collision_index,
       CASE WHEN w.all_votes >= 3 AND w.votes >= 0.8 * w.all_votes THEN w.value END AS weather_guess,
       CASE WHEN s.all_votes >= 3 AND s.votes >= 0.8 * s.all_votes THEN s.value END AS surface_guess
FROM stg_collision c
LEFT JOIN weather w ON w.collision_index = c.collision_index AND w.rk = 1
LEFT JOIN surface s ON s.collision_index = c.collision_index AND s.rk = 1;

-- Step 3: test the rule on crashes where the answer IS known, before trusting it on the ones where it isn't.
CREATE OR REPLACE TABLE fill_test AS
SELECT 'Weather' AS field, c.weather_raw AS actual, COUNT(*) AS tested,
       ROUND(100.0 * AVG((v.weather_guess = c.weather_raw)::INT), 1) AS pct_right
FROM stg_collision c JOIN neighbour_votes v USING (collision_index)
WHERE c.weather_raw IS NOT NULL AND v.weather_guess IS NOT NULL GROUP BY ROLLUP (2)
UNION ALL
SELECT 'Road surface', c.surface_raw, COUNT(*), ROUND(100.0 * AVG((v.surface_guess = c.surface_raw)::INT), 1)
FROM stg_collision c JOIN neighbour_votes v USING (collision_index)
WHERE c.surface_raw IS NOT NULL AND v.surface_guess IS NOT NULL GROUP BY ROLLUP (2);

-- Step 4: other small gaps. Use the most common value among similar crashes.
CREATE OR REPLACE TABLE speed_mode AS
SELECT area_code, road_class, MODE(speed_limit) AS speed_guess FROM stg_collision GROUP BY 1, 2;
CREATE OR REPLACE TABLE urban_mode AS
SELECT district_code, speed_limit, MODE(urban_rural) AS urban_guess FROM stg_collision GROUP BY 1, 2;
CREATE OR REPLACE TABLE light_mode AS
SELECT MONTH(crash_date) AS mth, crash_hour, MODE(light_raw) AS light_guess FROM stg_collision GROUP BY 1, 2;

-- Step 5: final table. Every filled value keeps a flag, and anything without good evidence stays 'Unknown'.
CREATE OR REPLACE TABLE clean_collision AS
SELECT
    ROW_NUMBER() OVER (ORDER BY c.crash_ts, c.collision_index) AS collision_id,
    c.* EXCLUDE (light_raw, weather_raw, surface_raw, urban_rural, speed_limit, road_class, road_type, junction),
    COALESCE(c.speed_limit, sm.speed_guess)                       AS speed_limit,
    COALESCE(c.road_class, 'Unknown')                             AS road_class,
    COALESCE(c.road_type, 'Unknown')                              AS road_type,
    COALESCE(c.junction, 'Unknown')                               AS junction,
    COALESCE(c.light_raw, lm.light_guess, 'Unknown')              AS light,
    COALESCE(c.weather_raw, v.weather_guess, 'Unknown')           AS weather,
    COALESCE(c.surface_raw, v.surface_guess, 'Unknown')           AS surface,
    COALESCE(c.urban_rural, um.urban_guess, 'Unknown')            AS urban_rural,
    c.weather_raw IS NULL AND v.weather_guess IS NOT NULL         AS weather_filled,
    c.surface_raw IS NULL AND v.surface_guess IS NOT NULL         AS surface_filled,
    c.speed_limit IS NULL AND sm.speed_guess IS NOT NULL          AS speed_filled,
    c.urban_rural IS NULL AND um.urban_guess IS NOT NULL          AS urban_filled,
    c.light_raw IS NULL AND lm.light_guess IS NOT NULL            AS light_filled
FROM stg_collision c
JOIN neighbour_votes v USING (collision_index)
LEFT JOIN speed_mode sm ON sm.area_code = c.area_code AND sm.road_class = c.road_class
LEFT JOIN urban_mode um ON um.district_code = c.district_code AND um.speed_limit = c.speed_limit
LEFT JOIN light_mode lm ON lm.mth = MONTH(c.crash_date) AND lm.crash_hour = c.crash_hour;
