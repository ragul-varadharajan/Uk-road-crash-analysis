-- 02 Profile: how much of each important column is unusable before cleaning?
-- DfT writes "missing" as -1 and "unknown" as 9 or 99 depending on the column, so NULL checks alone find nothing.
CREATE OR REPLACE TABLE profile_before AS
SELECT 'collision' AS source, 'Weather' AS field, COUNT(*) AS total_rows, COUNT(*) FILTER (weather_conditions IN ('-1','9')) AS missing_rows FROM raw_collision
UNION ALL SELECT 'collision','Road surface',COUNT(*),COUNT(*) FILTER (road_surface_conditions IN ('-1','9')) FROM raw_collision
UNION ALL SELECT 'collision','Light',COUNT(*),COUNT(*) FILTER (light_conditions = '-1') FROM raw_collision
UNION ALL SELECT 'collision','Road type',COUNT(*),COUNT(*) FILTER (road_type IN ('-1','9')) FROM raw_collision
UNION ALL SELECT 'collision','Speed limit',COUNT(*),COUNT(*) FILTER (speed_limit = '-1') FROM raw_collision
UNION ALL SELECT 'collision','Junction (new codes)',COUNT(*),COUNT(*) FILTER (junction_detail IN ('-1','99')) FROM raw_collision
UNION ALL SELECT 'collision','Junction (old codes)',COUNT(*),COUNT(*) FILTER (junction_detail_historic IN ('-1','99')) FROM raw_collision
UNION ALL SELECT 'collision','Urban or rural',COUNT(*),COUNT(*) FILTER (urban_or_rural_area IN ('-1','3')) FROM raw_collision
UNION ALL SELECT 'collision','Coordinates',COUNT(*),COUNT(*) FILTER (location_easting_osgr IS NULL) FROM raw_collision
UNION ALL SELECT 'collision','Local authority',COUNT(*),COUNT(*) FILTER (local_authority_highway_current = '-1') FROM raw_collision
UNION ALL SELECT 'vehicle','Driver age',COUNT(*),COUNT(*) FILTER (age_of_driver = '-1') FROM raw_vehicle
UNION ALL SELECT 'vehicle','Driver sex',COUNT(*),COUNT(*) FILTER (sex_of_driver IN ('-1','3')) FROM raw_vehicle
UNION ALL SELECT 'vehicle','Vehicle type',COUNT(*),COUNT(*) FILTER (vehicle_type IN ('-1','99')) FROM raw_vehicle
UNION ALL SELECT 'vehicle','Fuel',COUNT(*),COUNT(*) FILTER (propulsion_code = '-1') FROM raw_vehicle
UNION ALL SELECT 'vehicle','Vehicle age',COUNT(*),COUNT(*) FILTER (age_of_vehicle = '-1') FROM raw_vehicle
UNION ALL SELECT 'vehicle','Journey purpose',COUNT(*),COUNT(*) FILTER (journey_purpose_of_driver IN ('-1','6')) FROM raw_vehicle
UNION ALL SELECT 'casualty','Casualty age',COUNT(*),COUNT(*) FILTER (age_of_casualty = '-1') FROM raw_casualty
UNION ALL SELECT 'casualty','Casualty sex',COUNT(*),COUNT(*) FILTER (sex_of_casualty IN ('-1','9')) FROM raw_casualty
UNION ALL SELECT 'casualty','Home area deprivation',COUNT(*),COUNT(*) FILTER (casualty_imd_decile = '-1') FROM raw_casualty;
