-- 08 Cleaning log: before, filled and still missing for every field. This feeds the data quality page.
CREATE OR REPLACE TABLE cleaning_log AS
WITH after_clean AS (
 SELECT 'Weather' AS field, COUNT(*) FILTER (weather = 'Unknown') AS still_missing, 'Matched to nearby crashes at the same time' AS method FROM clean_collision
 UNION ALL SELECT 'Road surface', COUNT(*) FILTER (surface = 'Unknown'), 'Matched to nearby crashes at the same time' FROM clean_collision
 UNION ALL SELECT 'Light', COUNT(*) FILTER (light = 'Unknown'), 'Most common value for that month and hour' FROM clean_collision
 UNION ALL SELECT 'Road type', COUNT(*) FILTER (road_type = 'Unknown'), 'Left as Unknown' FROM clean_collision
 UNION ALL SELECT 'Speed limit', COUNT(*) FILTER (speed_limit IS NULL), 'Most common limit for that area and road class' FROM clean_collision
 UNION ALL SELECT 'Junction (old codes)', COUNT(*) FILTER (junction = 'Unknown'), 'Old and new code lists merged' FROM clean_collision
 UNION ALL SELECT 'Urban or rural', COUNT(*) FILTER (urban_rural = 'Unknown'), 'Most common value for that district and speed limit' FROM clean_collision
 UNION ALL SELECT 'Coordinates', COUNT(*) FILTER (easting IS NULL), 'Left empty, not shown on the map' FROM clean_collision
 UNION ALL SELECT 'Local authority', COUNT(*) FILTER (area_code IS NULL), 'Left empty' FROM clean_collision
 UNION ALL SELECT 'Driver age', COUNT(*) FILTER (driver_age IS NULL), 'Never guessed. Impossible ages removed' FROM clean_vehicle
 UNION ALL SELECT 'Driver sex', COUNT(*) FILTER (driver_sex IS NULL), 'Never guessed' FROM clean_vehicle
 UNION ALL SELECT 'Vehicle type', COUNT(*) FILTER (vehicle_type = 'Unknown'), 'Left as Unknown' FROM clean_vehicle
 UNION ALL SELECT 'Fuel', COUNT(*) FILTER (fuel = 'Unknown'), 'Filled when 95% of that model use one fuel' FROM clean_vehicle
 UNION ALL SELECT 'Vehicle age', COUNT(*) FILTER (vehicle_age IS NULL), 'Left empty. Ages over 60 removed' FROM clean_vehicle
 UNION ALL SELECT 'Casualty age', COUNT(*) FILTER (age IS NULL), 'Never guessed' FROM clean_casualty
 UNION ALL SELECT 'Casualty sex', COUNT(*) FILTER (sex = 'Unknown'), 'Never guessed' FROM clean_casualty
 UNION ALL SELECT 'Home area deprivation', COUNT(*) FILTER (deprivation_decile IS NULL), 'Left empty' FROM clean_casualty)
SELECT p.source, p.field, p.total_rows, p.missing_rows AS missing_before, a.still_missing, p.missing_rows - a.still_missing AS fixed,
       ROUND(100.0 * p.missing_rows / p.total_rows, 2) AS pct_missing_before, ROUND(100.0 * a.still_missing / p.total_rows, 2) AS pct_missing_after, a.method
FROM profile_before p JOIN after_clean a USING (field) ORDER BY pct_missing_before DESC;
