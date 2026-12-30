-- 04 Clean vehicles and casualties. Personal details are NOT guessed: a made-up age or sex would bias the results.
CREATE OR REPLACE TABLE clean_vehicle AS
WITH typed AS (
    SELECT collision_index, vehicle_reference::INT AS vehicle_reference, vehicle_type::INT AS vt,
           NULLIF(age_of_driver::INT, -1) AS driver_age,
           CASE sex_of_driver WHEN '1' THEN 'Male' WHEN '2' THEN 'Female' END AS driver_sex,
           NULLIF(age_of_vehicle::INT, -1) AS vehicle_age,
           NULLIF(engine_capacity_cc::INT, -1) AS engine_cc,
           CASE WHEN propulsion_code = '1' THEN 'Petrol' WHEN propulsion_code IN ('2') THEN 'Diesel'
                WHEN propulsion_code = '3' THEN 'Electric' WHEN propulsion_code IN ('8','12') THEN 'Hybrid'
                WHEN propulsion_code <> '-1' THEN 'Other fuel' END AS fuel,
           NULLIF(generic_make_model, '-1') AS make_model,
           escooter_flag = '1' AS is_escooter,
           CASE WHEN vehicle_manoeuvre = '6' THEN 'U-turn'
                WHEN vehicle_manoeuvre IN ('7','8') THEN 'Turning left' WHEN vehicle_manoeuvre IN ('9','10') THEN 'Turning right'
                WHEN vehicle_manoeuvre IN ('11','12') THEN 'Changing lane' WHEN vehicle_manoeuvre IN ('13','14','15') THEN 'Overtaking'
                WHEN vehicle_manoeuvre IN ('1','2','20') THEN 'Parked, parking or reversing'
                WHEN vehicle_manoeuvre IN ('3','4','5') THEN 'Stopping, waiting or moving off'
                WHEN vehicle_manoeuvre = '19' THEN 'Going ahead' ELSE 'Unknown' END AS manoeuvre
    FROM raw_vehicle
),
fuel_counts AS (
    SELECT make_model, fuel, COUNT(*) AS n, SUM(COUNT(*)) OVER (PARTITION BY make_model) AS n_model
    FROM typed WHERE fuel IS NOT NULL AND make_model IS NOT NULL GROUP BY 1, 2
),
fuel_by_model AS (   -- fill fuel only for models where at least 95% of known examples use the same one
    SELECT make_model, fuel AS fuel_guess FROM fuel_counts WHERE n_model >= 20 AND n >= 0.95 * n_model
)
SELECT t.* EXCLUDE (vt, driver_age, vehicle_age, engine_cc, fuel),
       CASE WHEN is_escooter THEN 'E-scooter' WHEN vt = 1 THEN 'Pedal cycle' WHEN vt IN (2,3,4,5,23,97) THEN 'Motorcycle'
            WHEN vt = 9 THEN 'Car' WHEN vt = 8 THEN 'Taxi' WHEN vt IN (10,11) THEN 'Bus or minibus'
            WHEN vt = 19 THEN 'Van' WHEN vt IN (20,21,98) THEN 'Lorry' WHEN vt IN (-1,99) THEN 'Unknown' ELSE 'Other' END AS vehicle_type,
       -- a five-year-old cannot have been driving a car, so those ages are treated as typing errors
       CASE WHEN vt IN (8,9,10,11,19,20,21,98) AND driver_age < 12 THEN NULL ELSE driver_age END AS driver_age,
       CASE WHEN vehicle_age > 60 THEN NULL ELSE vehicle_age END AS vehicle_age,
       CASE WHEN vt = 9 AND engine_cc NOT BETWEEN 50 AND 8500 THEN NULL ELSE engine_cc END AS engine_cc,
       COALESCE(t.fuel, g.fuel_guess, 'Unknown') AS fuel,
       t.fuel IS NULL AND g.fuel_guess IS NOT NULL AS fuel_filled
FROM typed t LEFT JOIN fuel_by_model g USING (make_model);

CREATE OR REPLACE TABLE clean_casualty AS
SELECT collision_index, vehicle_reference::INT AS vehicle_reference, casualty_reference::INT AS casualty_reference,
       casualty_severity::INT AS severity, casualty_adjusted_severity_serious::DOUBLE AS adj_serious,
       CASE casualty_class WHEN '1' THEN 'Driver or rider' WHEN '2' THEN 'Passenger' ELSE 'Pedestrian' END AS casualty_class,
       CASE WHEN casualty_type = '0' THEN 'Pedestrian' WHEN escooter_flag = '1' THEN 'E-scooter user' WHEN casualty_type = '1' THEN 'Cyclist'
            WHEN casualty_type IN ('2','3','4','5','23','97') THEN 'Motorcyclist' WHEN casualty_type IN ('8','9') THEN 'Car or taxi occupant'
            WHEN casualty_type IN ('10','11') THEN 'Bus occupant' WHEN casualty_type IN ('19','20','21','98') THEN 'Van or lorry occupant'
            ELSE 'Other' END AS road_user,
       CASE sex_of_casualty WHEN '1' THEN 'Male' WHEN '2' THEN 'Female' ELSE 'Unknown' END AS sex,
       NULLIF(age_of_casualty::INT, -1) AS age,
       CASE WHEN age_of_casualty = '-1' THEN 'Unknown' WHEN age_of_casualty::INT < 16 THEN '0-15' WHEN age_of_casualty::INT < 20 THEN '16-19'
            WHEN age_of_casualty::INT < 25 THEN '20-24' WHEN age_of_casualty::INT < 35 THEN '25-34' WHEN age_of_casualty::INT < 45 THEN '35-44'
            WHEN age_of_casualty::INT < 55 THEN '45-54' WHEN age_of_casualty::INT < 65 THEN '55-64' WHEN age_of_casualty::INT < 75 THEN '65-74'
            ELSE '75+' END AS age_band,
       NULLIF(casualty_imd_decile::INT, -1) AS deprivation_decile
FROM raw_casualty;
