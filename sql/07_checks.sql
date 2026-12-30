-- 07 Checks: the build stops if any of these is not zero.
SELECT 'Crashes lost or added' AS check_name, ABS((SELECT COUNT(*) FROM raw_collision) - (SELECT COUNT(*) FROM fact_collision)) AS problems
UNION ALL SELECT 'Vehicles lost or added', ABS((SELECT COUNT(*) FROM raw_vehicle) - (SELECT COUNT(*) FROM fact_vehicle))
UNION ALL SELECT 'Casualties lost or added', ABS((SELECT COUNT(*) FROM raw_casualty) - (SELECT COUNT(*) FROM fact_casualty))
UNION ALL SELECT 'Duplicate crash ids', (SELECT COUNT(*) - COUNT(DISTINCT collision_id) FROM fact_collision)
UNION ALL SELECT 'Deaths differ from raw file', ABS((SELECT COUNT(*) FROM raw_casualty WHERE casualty_severity = '1') - (SELECT COUNT(*) FROM fact_casualty WHERE severity = 1))
UNION ALL SELECT 'Crash severity differs from its worst casualty', (SELECT COUNT(*) FROM (SELECT collision_id, MIN(severity) AS worst FROM fact_casualty GROUP BY 1) JOIN fact_collision USING (collision_id) WHERE worst <> severity)
UNION ALL SELECT 'Casualty count differs from casualty rows', (SELECT COUNT(*) FROM (SELECT collision_id, COUNT(*) AS n FROM fact_casualty GROUP BY 1) JOIN fact_collision USING (collision_id) WHERE n <> casualties)
UNION ALL SELECT 'Known weather changed by cleaning', (SELECT COUNT(*) FROM stg_collision s JOIN clean_collision c USING (collision_index) WHERE s.weather_raw IS NOT NULL AND s.weather_raw <> c.weather)
UNION ALL SELECT 'Dates outside 2021 to 2025', (SELECT COUNT(*) FROM fact_collision WHERE YEAR(crash_date) NOT BETWEEN 2021 AND 2025)
UNION ALL SELECT 'Area codes with no name', (SELECT COUNT(*) FROM dim_area WHERE area = 'Unknown' OR region IS NULL OR nation IS NULL);
