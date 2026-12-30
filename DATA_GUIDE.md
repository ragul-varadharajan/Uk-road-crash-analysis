# Data guide

What's in each table in [`data/model/`](data/model). The three big ones are zipped CSV files (`.csv.gz`).

## How the tables join

`fact_casualty` and `fact_vehicle` join to `fact_collision` on `collision_id`. `fact_collision` joins to the `dim_` tables on their key columns, and to `dim_date` on `crash_date`.

## Main tables

**fact_collision**: one row per crash (513,801)

| Column | Meaning |
|---|---|
| collision_id | Crash number, made for this project |
| crash_date, crash_hour | When it happened. Hour is 0 to 23 |
| area_code | Local authority, joins to `dim_area` |
| grid_key, road_key, conditions_key | Joins to `dim_grid`, `dim_road` and `dim_conditions` |
| severity | 1 = fatal, 2 = serious, 3 = slight |
| adj_serious | Chance from 0 to 1 that it counts as serious under the newer recording method, from the Department for Transport |
| vehicles, casualties | How many vehicles were involved and people were hurt |

**fact_casualty**: one row per person hurt (652,821)

| Column | Meaning |
|---|---|
| severity, adj_serious | Same as above, but for the person |
| casualty_class | Driver or rider, passenger, or pedestrian |
| road_user, road_group | How they were travelling. The group version keeps the four biggest and puts the rest in Other |
| sex, age_band | Unknown where it wasn't recorded |
| deprivation_decile | Home area, 1 = most deprived tenth, 10 = least. Empty for about half of casualties in Wales |

**fact_vehicle**: one row per vehicle (937,265)

| Column | Meaning |
|---|---|
| vehicle_type, fuel | Fuel is unknown for 23% of vehicles |
| manoeuvre | What the vehicle was doing |
| driver_sex, driver_age_band | Driver age is unknown for 15% |
| vehicle_age_band | Unknown for 23% |

**fact_traffic**: one row per area and year (1,031)

| Column | Meaning |
|---|---|
| traffic_date | 1 January of the year |
| billion_miles | Miles driven by all motor vehicles, in billions |
| area_crashes, area_fatal | Crashes in that area and year, used for rates per mile |

## Lookup tables

| Table | Rows | What it holds |
|---|---|---|
| dim_area | 207 | Local authority, nation, region and a central point |
| dim_road | 1,841 | Every mix of speed limit, road class, road type, junction and urban or rural |
| dim_conditions | 92 | Every mix of light, weather and road surface |
| dim_grid | 2,349 | 10 km squares, as km east and north on the British National Grid |
| dim_date | 1,826 | Every day from 2021 to 2025 |

## Results tables

| Table | What it holds |
|---|---|
| wales_20mph | Rolling 12-month crashes in Wales and England. 100 = the 12 months to August 2023 |
| risk_factors | Odds ratios from the risk model with their 95% range |
| cleaning_log | Missing values before and after cleaning, for each field |
| fill_test | How often the weather and road surface rule was right |
