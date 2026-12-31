# What makes road crashes deadly in Great Britain?

This project looks at every injury crash reported to police in England, Scotland and Wales from 2021 to 2025, to find out what makes some of them deadly. It covers **513,801 crashes, 937,265 vehicles and 652,821 people hurt, 8,033 of whom died**. I cleaned and modelled the data in SQL, then built a nine-page Power BI dashboard.

![Dashboard overview](images/dashboard_overview.png)

## What I found

**Fast roads are far deadlier.** With other factors held equal, a crash on a 60 mph road has 3.8 times the odds of being fatal of one on a 30 mph road. Rural 60 mph roads have 12% of crashes but 31% of fatal crashes.

![What raises the odds that a crash is fatal](images/risk.png)

**Most crashes are in and around the cities.** Per mile driven, though, the highest fatal rates are mostly in rural areas such as Powys and Lincolnshire.

<img src="images/map.png" alt="Map of crashes in Great Britain" width="420">

**Late afternoon is the busiest time, but the small hours are the deadliest.** At 4am, 41 in every 1,000 crashes are fatal. At 8am it is 8.

![Fatal crashes by day and hour](images/hours.png)

**Pedestrians and motorcyclists are 27% of the people hurt and 45% of the people killed.**

![Who gets hurt and who dies](images/road_users.png)

**Crashes in Wales fell after the default 20 mph limit.** In the first year, crashes on 20 and 30 mph roads fell 21.4% in Wales and 3.9% in England, where the default stayed at 30. That is about 18% fewer crashes than England's trend would suggest (95% range: 12% to 24%). Faster roads in Wales barely changed.

![Crashes in Wales and England before and after 20 mph](images/wales.png)

**Fog looks deadlier than it is.** 28 in every 1,000 crashes in fog are fatal, almost double the rate in fine weather. Once speed, light and road type are counted, the difference goes away.

**People from poorer areas are hurt more often.** In England, 1.8 times as many casualties live in the most deprived tenth of areas as in the least deprived tenth.

All the query results are in [RESULTS.md](RESULTS.md).

## Cleaning the data

The raw files use codes such as -1, 9 and 99 for missing values, and the code lists changed in 2024. Everything is handled in [`sql/03_clean_collision.sql`](sql/03_clean_collision.sql) and [`sql/04_clean_people_vehicles.sql`](sql/04_clean_people_vehicles.sql).

| Problem | What I did | Result |
|---|---|---|
| Weather missing in 14,578 crashes | Used at least 3 crashes within 30 km and 2 hours, when 80% of them agreed | 6,023 filled, 8,555 left as unknown |
| Road surface missing in 10,248 crashes | Same rule | 5,052 filled, 5,196 left as unknown |
| Junction codes changed in 2024 | Merged the old and new lists | Missing down from 155,974 to 21,411 |
| Fuel type missing | Filled only when 95% of that vehicle model use one fuel | 3,477 filled |
| Impossible driver and vehicle ages | Removed | 227 values |
| Driver age, casualty age and sex missing | Never guessed | Kept as unknown |

I tested the weather and surface rule on more than 113,000 crashes where the answer was already known. It got **92% of weather and 94% of surfaces right**. Part of that is easy, because 89% of those crashes were in fine weather anyway. It finds 65% of rainy crashes and almost never spots fog, so I only use it to fill gaps and never to change a recorded value.

## Power BI dashboard

![Wales 20 mph page](images/dashboard_wales.png)

Open [`powerbi/RoadCrashes.pbip`](powerbi) in Power BI Desktop and press **Refresh**. If it asks how to connect, choose **Anonymous**. The data loads from this repo.

It has a star schema with three fact tables, and pages for the overview, time, place, roads and conditions, people, vehicles, Wales 20 mph, risk factors and data cleaning. Use the menu on the left to move around (hold **Ctrl** while clicking in Power BI Desktop), and the year and region filters at the top.

The icons are from [Lucide](https://lucide.dev).

## Run it yourself

```
pip install -r requirements.txt
python scripts/download.py       # about 255 MB from the Department for Transport
python scripts/build.py          # runs the SQL, the checks and the exports
python scripts/risk_model.py     # logistic regression
python scripts/charts.py
python scripts/make_powerbi.py
```

| Folder | What's in it |
|---|---|
| `sql/` | Load, profile, clean, model, analyse, check and log, in order |
| `scripts/` | Download, build, risk model, charts and dashboard |
| `data/model/` | The clean tables that Power BI loads, explained in [DATA_GUIDE.md](DATA_GUIDE.md) |
| `powerbi/` | The dashboard |

The build stops if any of ten checks fails, for example if a crash is lost or the number of deaths differs from the raw file.

Found a mistake or have an idea? See [CONTRIBUTING.md](CONTRIBUTING.md).

## Limits

- Only crashes reported to police are here. Many minor ones never are.
- The risk model compares crashes that happened. It shows what goes with a crash being fatal, not what causes crashes. It ranks a 2025 fatal crash above a non-fatal one 81% of the time (AUC 0.81) when trained on 2021 to 2024.
- The Wales result is strong evidence but not proof. Traffic or reporting may have changed too.
- Serious injuries use the Department for Transport's adjusted figures, because police forces changed how they record them.
- Junction types are only compared for 2021 to 2023, because roundabouts are recorded differently from 2024.
- Early 2021 had Covid restrictions, so traffic was lower that year.

## Data

Area names come from the [stats19](https://github.com/ropensci/stats19) R package. The rest is official data:


[Road Safety Data](https://www.data.gov.uk/dataset/cb7ae6f0-4be6-4935-9277-47e5ce24a11f/road-safety-data) and [road traffic statistics](https://roadtraffic.dft.gov.uk/downloads) from the Department for Transport. Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
