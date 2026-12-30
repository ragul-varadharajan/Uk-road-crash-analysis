"""Which factors go with a crash being fatal, once the others are held constant? Logistic regression on every crash."""
import pathlib, duckdb, numpy as np, pandas as pd, statsmodels.api as sm
from sklearn.metrics import roc_auc_score
root = pathlib.Path(__file__).resolve().parents[1]
db = duckdb.connect(str(root / "rs.duckdb"))
d = db.execute("""
WITH k AS (SELECT collision_index, MAX((casualty_class = 'Pedestrian')::INT) pedestrian, MAX((COALESCE(age, 0) >= 75)::INT) aged_75_plus FROM clean_casualty GROUP BY 1),
     v AS (SELECT collision_index, MAX((vehicle_type = 'Motorcycle')::INT) motorcycle, MAX((vehicle_type = 'Pedal cycle')::INT) cyclist,
                  MAX((vehicle_type = 'Lorry')::INT) lorry, MAX((vehicle_type = 'Bus or minibus')::INT) bus FROM clean_vehicle GROUP BY 1)
SELECT (severity = 1)::INT fatal, YEAR(crash_date) yr, speed_limit, light, weather, surface, urban_rural, road_type, road_class, junction, crash_hour, vehicles, k.* EXCLUDE (collision_index), v.* EXCLUDE (collision_index)
FROM clean_collision JOIN k USING (collision_index) JOIN v USING (collision_index)""").df()
F = {  # label: (group, true/false column, compared with)
 "Speed limit 20 mph": ("Speed", d.speed_limit == 20, "30 mph"), "Speed limit 40 mph": ("Speed", d.speed_limit == 40, "30 mph"),
 "Speed limit 50 mph": ("Speed", d.speed_limit == 50, "30 mph"), "Speed limit 60 mph": ("Speed", d.speed_limit == 60, "30 mph"),
 "Speed limit 70 mph": ("Speed", d.speed_limit == 70, "30 mph"),
 "Dark, no working lights": ("Light", d.light == "Dark, no working lights", "daylight"), "Dark, street lights on": ("Light", d.light == "Dark, street lights on", "daylight"),
 "Midnight to 5am": ("Time", d.crash_hour < 5, "other hours"), "Rural road": ("Place", d.urban_rural == "Rural", "urban road"),
 "Dual carriageway": ("Place", d.road_type == "Dual carriageway", "single carriageway"),
 "At a junction": ("Place", ~d.junction.isin(["Not at a junction", "Unknown"]), "away from junctions"),
 "Rain": ("Weather", d.weather == "Rain", "fine weather"), "Fog or mist": ("Weather", d.weather == "Fog or mist", "fine weather"),
 "Pedestrian hurt": ("People", d.pedestrian == 1, "no pedestrian hurt"), "Someone aged 75+ hurt": ("People", d.aged_75_plus == 1, "nobody 75+ hurt"),
 "Motorcycle involved": ("Vehicles", d.motorcycle == 1, "no motorcycle"), "Pedal cycle involved": ("Vehicles", d.cyclist == 1, "no pedal cycle"),
 "Lorry involved": ("Vehicles", d.lorry == 1, "no lorry"), "Single vehicle, no pedestrian": ("Vehicles", (d.vehicles == 1) & (d.pedestrian == 0), "other crashes")}
X = pd.DataFrame({k: v[1].astype(float) for k, v in F.items()})
# Controls that are in the model but not reported
for c in ("One way street", "Roundabout", "Slip road", "Unknown"): X["_rt_" + c] = (d.road_type == c).astype(float)
for c in ("Unknown", "Other", "Snow"): X["_w_" + c] = (d.weather == c).astype(float)
X["_light_unknown"] = (d.light == "Dark, lighting unknown").astype(float); X["_junction_unknown"] = (d.junction == "Unknown").astype(float)
X = sm.add_constant(X); train = d.yr < 2025
auc = roc_auc_score(d.fatal[~train], sm.Logit(d.fatal[train], X[train]).fit(disp=0).predict(X[~train]))
fit = sm.Logit(d.fatal, X).fit(disp=0); ci = fit.conf_int()
out = pd.DataFrame([{"factor": k, "factor_group": v[0], "compared_with": v[2], "crashes": int(v[1].sum()), "odds_ratio": round(np.exp(fit.params[k]), 2),
                     "low_95": round(np.exp(ci.loc[k, 0]), 2), "high_95": round(np.exp(ci.loc[k, 1]), 2)} for k, v in F.items()]).sort_values("odds_ratio", ascending=False)
(root / "data/model").mkdir(exist_ok=True, parents=True)
out.to_csv(root / "data/model/risk_factors.csv", index=False)
print(out.to_string(index=False)); print(f"\nAUC on 2025, trained on 2021 to 2024: {auc:.3f}")
