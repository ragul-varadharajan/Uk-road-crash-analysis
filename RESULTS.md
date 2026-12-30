# Query results

Written by `scripts/build.py` from `sql/06_analysis.sql`.

## Q1. Is it getting safer? Serious injuries use DfT's adjusted figures, because police changed how they record severity.

```
 year  crashes  fatal_crashes  serious_crashes_adjusted  fatal_per_1000  pct_change
 2021   101087           1474                   22658.0            14.6         NaN
 2022   106004           1602                   24627.0            15.1         4.9
 2023   104258           1522                   24644.0            14.6        -1.6
 2024   100927           1502                   24693.0            14.9        -3.2
 2025   101525           1453                   25743.0            14.3         0.6
```

## Q2. Which hours are busiest, and which are deadliest?

```
 crash_hour  crashes  fatal_per_1000  busiest_rank  deadliest_rank
          0     8110            32.4            19               5
          1     5610            32.3            20               6
          2     4106            35.8            22               3
          3     3424            37.7            23               2
          4     3138            41.1            24               1
          5     4798            34.8            21               4
          6     9561            19.9            18              10
          7    20613            11.6            13              19
          8    32860             7.9             6              24
          9    22525            12.1            12              18
         10    22557            13.7            11              15
         11    26027            14.4            10              13
         12    29671            13.5             8              16
         13    30820            12.8             7              17
         14    32953            13.9             5              14
         15    42210            10.9             3              22
         16    42895            11.1             2              21
         17    44792            10.7             1              23
         18    35936            11.5             4              20
         19    27845            14.5             9              12
         20    20492            18.3            14              11
         21    16902            23.0            15               9
         22    14650            23.8            16               8
         23    11306            25.6            17               7
```

## Q3. How does the speed limit change the picture, in towns and in the countryside?

```
 speed_limit urban_rural  crashes  fatal_crashes  fatal_per_1000  pct_of_crashes  pct_of_fatal
          20       Rural     4081             45            11.0             0.8           0.6
          20       Urban    84015            365             4.3            16.4           4.8
          30       Rural    39493            464            11.7             7.7           6.1
          30       Urban   227835           1861             8.2            44.3          24.6
          40       Rural    22250            468            21.0             4.3           6.2
          40       Urban    22500            336            14.9             4.4           4.4
          50       Rural    17325            570            32.9             3.4           7.5
          50       Urban     5341             84            15.7             1.0           1.1
          60       Rural    60703           2371            39.1            11.8          31.4
          60       Urban     2000             38            19.0             0.4           0.5
          70       Rural    24605            855            34.7             4.8          11.3
          70       Urban     3653             96            26.3             0.7           1.3
```

## Q4. Does lighting matter on fast roads, comparing like with like?

```
 speed_group                   light  crashes  fatal_per_1000
20 or 30 mph Dark, no working lights     6425            15.6
20 or 30 mph  Dark, street lights on    87013            12.0
20 or 30 mph                Daylight   255526             6.0
40 or 50 mph Dark, no working lights     5737            45.3
40 or 50 mph  Dark, street lights on    12709            26.8
40 or 50 mph                Daylight    48041            17.2
60 or 70 mph Dark, no working lights    18982            55.7
60 or 70 mph                Daylight    64650            32.1
60 or 70 mph  Dark, street lights on     6122            28.1
```

## Q5. Who dies? Share of casualties against share of deaths.

```
            road_user  casualties  deaths  pct_of_casualties  pct_of_deaths
 Car or taxi occupant      354843    3510               54.4           43.7
           Pedestrian       94398    1924               14.5           24.0
         Motorcyclist       81166    1701               12.4           21.2
              Cyclist       77741     450               11.9            5.6
Van or lorry occupant       22950     269                3.5            3.3
                Other        4568     111                0.7            1.4
       E-scooter user        5631      42                0.9            0.5
         Bus occupant       11524      26                1.8            0.3
```

## Q6. Age and sex of the people killed

```
age_band  men_killed  women_killed  deaths_per_1000_casualties
    0-15         155            77                         4.0
   16-19         500           112                        11.6
   20-24         616           118                        10.3
   25-34        1049           225                         9.5
   35-44         848           183                         9.9
   45-54         761           179                        11.4
   55-64         821           227                        15.5
   65-74         562           244                        22.6
     75+         809           547                        42.3
 Unknown           0             0                         0.0
```

## Q7. Are people from poorer areas hurt more? Each tenth holds about the same number of neighbourhoods.

```
 deprivation_decile  casualties  pedestrians  deaths  times_least_deprived
                  1       66915        12304     658                  1.82
                  2       68444        11349     574                  1.86
                  3       65857        10079     555                  1.79
                  4       61417         8607     590                  1.67
                  5       57000         7447     632                  1.55
                  6       53515         6497     671                  1.45
                  7       48289         5760     554                  1.31
                  8       45890         5447     541                  1.25
                  9       42043         4846     522                  1.14
                 10       36795         4316     456                  1.00
```

## Q8. Where is the risk highest once traffic is counted? 2023 to 2025, areas with at least 2 billion vehicle miles.

```
                       area               region  crashes  fatal  billion_miles  crashes_per_billion_miles  fatal_per_billion_miles  fatal_rank  rank_in_region
                      Powys                Wales      989     33            3.1                      324.0                     10.8           1               1
               Lincolnshire        East Midlands     5159    125           13.1                      393.0                      9.5           2               1
              East Ayrshire             Scotland      259     20            2.2                      118.0                      9.1           3               1
                 Shropshire        West Midlands     1075     55            6.5                      165.0                      8.4           4               1
                    Wrexham                Wales      327     17            2.0                      161.0                      8.4           5               2
                   Highland             Scotland      777     48            5.9                      132.0                      8.2           6               2
Kingston upon Hull, City of Yorkshire and Humber     1978     18            2.3                      877.0                      8.0           7               1
                      Angus             Scotland      279     16            2.1                      132.0                      7.6           8               3
            Carmarthenshire                Wales     1014     28            3.9                      263.0                      7.3           9               3
           Scottish Borders             Scotland      268     17            2.4                      113.0                      7.2          10               4
                  Redbridge               London     1867     15            2.2                      868.0                      7.0          11               1
   Herefordshire, County of        West Midlands      914     26            3.7                      245.0                      7.0          12               2
                     Durham           North East     1354     59            8.5                      159.0                      6.9          13               1
                 Calderdale Yorkshire and Humber     1087     20            2.9                      375.0                      6.9          14               2
                   Bradford Yorkshire and Humber     3042     31            4.5                      675.0                      6.9          15               3
```

## Q9. Did crashes fall in Wales after the default 20 mph limit (17 September 2023)? England is the comparison.

```
 nation               roads  year_before  year_1  year_2  year_1_change_pct  year_2_change_pct
  Wales 20 and 30 mph roads         1922    1511    1450              -21.4              -24.6
England 20 and 30 mph roads        68341   65653   65852               -3.9               -3.6
  Wales        Faster roads         1483    1440    1496               -2.9                0.9
England        Faster roads        28983   28411   28543               -2.0               -1.5
```

## Q10. How sure is the Wales result? Year 1 change in Wales divided by the change in England, with a 95% range.

```
 extra_change_pct   low  high
            -18.2 -23.6 -12.4
```

## Q11. Rolling 12-month deaths, to see past the seasons

```
     month  deaths  deaths_last_12_months
2025-12-01     145                 1538.0
2025-11-01     124                 1539.0
2025-10-01     136                 1557.0
2025-09-01     119                 1543.0
2025-08-01     147                 1544.0
2025-07-01     136                 1562.0
```
