-- 01 Load: every column comes in as text, so nothing is silently changed on the way in.
CREATE OR REPLACE TABLE raw_collision AS SELECT * FROM read_csv('data/raw/collision.csv', all_varchar = true);
CREATE OR REPLACE TABLE raw_vehicle   AS SELECT * FROM read_csv('data/raw/vehicle.csv',   all_varchar = true);
CREATE OR REPLACE TABLE raw_casualty  AS SELECT * FROM read_csv('data/raw/casualty.csv',  all_varchar = true);
CREATE OR REPLACE TABLE raw_traffic   AS SELECT * FROM read_csv('data/raw/traffic.csv',   all_varchar = true);
CREATE OR REPLACE TABLE area_names    AS SELECT * FROM read_csv('data/lookup/area_names.csv', all_varchar = true);
