"""Writes the Power BI project: a star schema with DAX measures, a theme and nine report pages."""
import json, pathlib, shutil, uuid
top = pathlib.Path(__file__).resolve().parents[1]; root = top / "powerbi"; N = "RoadCrashes"
RAW = "https://raw.githubusercontent.com/ragul-varadharajan/uk-road-crash-analysis/main/data/model/"
S = "https://developer.microsoft.com/json-schemas/fabric/"
NAVY, INK, MUTED, BLUE, RED, GREY = "#14213D", "#1F2937", "#5B6472", "#257DE0", "#C8322F", "#EEF1F5"
def w(path, content):
    p = root / path; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content if isinstance(content, str) else json.dumps(content, indent=2))
shutil.rmtree(root, ignore_errors=True)
m, r = f"{N}.SemanticModel", f"{N}.Report"
w(f"{N}.pbip", {"$schema": S+"pbip/pbipProperties/1.0.0/schema.json", "version": "1.0", "artifacts": [{"report": {"path": r}}], "settings": {"enableAutoRecovery": True}})
w(f"{m}/definition.pbism", {"version": "4.2", "settings": {}})
w(f"{m}/definition/database.tmdl", "database\n\tcompatibilityLevel: 1567\n")

# ---------- model ----------
TYPES = {"d": ("dateTime", "type date"), "s": ("string", "type text"), "n": ("double", "type number"), "i": ("int64", "Int64.Type")}
def table(name, cols, measures=(), sort={}, key=None, gz=False):
    out = [f"table {name}\n" + ("\tdataCategory: Time\n" if name == "dim_date" else "")]
    for mname, dax, fmt in measures:
        out.append(f"\tmeasure '{mname}' = {dax}\n" + (f"\t\tformatString: {fmt}\n" if fmt else ""))
    for c, t in (x.split(":") for x in cols.split()):
        out.append(f"\tcolumn {c}\n\t\tdataType: {TYPES[t][0]}\n" + ("\t\tisKey\n" if c == key else "") + ("\t\tisHidden\n" if c.endswith("_key") or c == "collision_id" else "")
                   + ("\t\tformatString: dd mmm yyyy\n" if t == "d" else "") + f"\t\tsummarizeBy: none\n\t\tsourceColumn: {c}\n" + (f"\t\tsortByColumn: {sort[c]}\n" if c in sort else ""))
    types = ", ".join('{"%s", %s}' % (c, TYPES[t][1]) for c, t in (x.split(":") for x in cols.split()))
    src = f'Binary.Decompress(Web.Contents("{RAW}{name}.csv.gz"), Compression.GZip)' if gz else f'Web.Contents("{RAW}{name}.csv")'
    I = "\t\t\t\t"
    out.append(f"\tpartition {name} = m\n\t\tmode: import\n\t\tsource =\n{I}let\n{I}    Source = Csv.Document({src}, [Delimiter=\",\", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n"
               f"{I}    Headers = Table.PromoteHeaders(Source),\n{I}    Typed = Table.TransformColumnTypes(Headers, {{{types}}}, \"en-US\")\n{I}in\n{I}    Typed\n")
    w(f"{m}/definition/tables/{name}.tmdl", "\n".join(out))

def bins(value, steps, last): return "VAR v = " + value + " RETURN SWITCH(TRUE(), ISBLANK(v), \"#FFFFFF\", " + ", ".join(f'v < {a}, "{c}"' for a, c in steps) + f', "{last}")'
HEAT = [(8, "#FBE9E7"), (12, "#F6C9C3"), (18, "#EFA198"), (25, "#E3766D"), (35, "#D04A45")]
int_, one, pct = "#,0", "#,0.0", "0.0%"
table("dim_date", "date:d year:i month_number:i month_name:s month_start:d weekday_number:i weekday:s", sort={"month_name": "month_number", "weekday": "weekday_number"}, key="date")
table("dim_area", "area_code:s area:s nation:s region:s latitude:n longitude:n")
table("dim_road", "road_key:i speed_limit:i road_class:s road_type:s junction:s urban_rural:s")
table("dim_conditions", "conditions_key:i light:s weather:s surface:s")
table("dim_grid", "grid_key:i km_east:i km_north:i", [("Km east", "AVERAGE(dim_grid[km_east])", int_), ("Km north", "AVERAGE(dim_grid[km_north])", int_)])
table("fact_collision", "collision_id:i crash_date:d crash_hour:i area_code:s grid_key:i road_key:i conditions_key:i severity:i adj_serious:n vehicles:i casualties:i", [
    ("Total crashes", "COUNTROWS(fact_collision)", int_),
    ("Fatal crashes", "CALCULATE([Total crashes], fact_collision[severity] = 1)", int_),
    ("Fatal per 1,000 crashes", "DIVIDE([Fatal crashes], [Total crashes]) * 1000", one),
    ("Crashes last year", "CALCULATE([Total crashes], SAMEPERIODLASTYEAR(dim_date[date]))", int_),
    ("Crashes change", "IF(HASONEVALUE(dim_date[year]), DIVIDE([Total crashes] - [Crashes last year], [Crashes last year]))", "+0.0%;-0.0%;0.0%"),
    ("Share of crashes", "DIVIDE([Total crashes], CALCULATE([Total crashes], ALLSELECTED(dim_road)))", pct),
    ("Share of fatal crashes", "DIVIDE([Fatal crashes], CALCULATE([Fatal crashes], ALLSELECTED(dim_road)))", pct),
    ("Fatal per 1,000 (2021 to 2023)", "CALCULATE([Fatal per 1,000 crashes], KEEPFILTERS(dim_date[year] <= 2023), KEEPFILTERS(dim_road[junction] <> \"Unknown\"))", one),
    ("Fatal per 1,000 (known conditions)", "CALCULATE([Fatal per 1,000 crashes], KEEPFILTERS(dim_conditions[weather] <> \"Unknown\"))", one),
    ("Fatal per 1,000 (known light)", "CALCULATE([Fatal per 1,000 crashes], KEEPFILTERS(dim_conditions[light] <> \"Dark, lighting unknown\"))", one),
    ("Heat colour", bins("[Fatal per 1,000 crashes]", HEAT, "#A61C1C"), None),
    ("Map colour", bins("[Total crashes]", [(20, "#C9DDF6"), (100, "#93BDEE"), (400, "#4F93E0"), (1500, "#1F62B5")], "#0B2F63"), None)], gz=True)
table("fact_casualty", "collision_id:i severity:i casualty_class:s road_user:s sex:s age_band:s deprivation_decile:i adj_serious:n", [
    ("Total casualties", "COUNTROWS(fact_casualty)", int_),
    ("Deaths", "CALCULATE([Total casualties], fact_casualty[severity] = 1)", int_),
    ("Seriously hurt", "SUM(fact_casualty[adj_serious])", int_),
    ("Deaths per 1,000 casualties", "DIVIDE([Deaths], [Total casualties]) * 1000", one),
    ("Deaths change", "VAR prev = CALCULATE([Deaths], SAMEPERIODLASTYEAR(dim_date[date])) RETURN IF(HASONEVALUE(dim_date[year]), DIVIDE([Deaths] - prev, prev))", "+0.0%;-0.0%;0.0%"),
    ("Deaths in last 12 months", "VAR d = MAX(dim_date[date]) RETURN IF(d >= DATE(2021, 12, 31), CALCULATE([Deaths], DATESINPERIOD(dim_date[date], d, -12, MONTH)))", int_),
    ("Share of casualties", "DIVIDE([Total casualties], CALCULATE([Total casualties], ALLSELECTED(fact_casualty[road_user])))", pct),
    ("Share of deaths", "DIVIDE([Deaths], CALCULATE([Deaths], ALLSELECTED(fact_casualty[road_user])))", pct),
    ("Casualties in England by home area", "CALCULATE([Total casualties], KEEPFILTERS(dim_area[nation] = \"England\"), KEEPFILTERS(NOT ISBLANK(fact_casualty[deprivation_decile])))", int_)], gz=True)
table("fact_vehicle", "collision_id:i vehicle_type:s fuel:s manoeuvre:s driver_sex:s driver_age_band:s vehicle_age_band:s", [
    ("Total vehicles", "COUNTROWS(fact_vehicle)", int_),
    ("Vehicles in fatal crashes", "CALCULATE([Total vehicles], fact_collision[severity] = 1)", int_),
    ("In a fatal crash, per 1,000 vehicles", "DIVIDE([Vehicles in fatal crashes], [Total vehicles]) * 1000", one),
    ("Per 1,000 drivers (known age)", "CALCULATE([In a fatal crash, per 1,000 vehicles], KEEPFILTERS(fact_vehicle[driver_age_band] <> \"Unknown\"))", one),
    ("Per 1,000 (known vehicle age)", "CALCULATE([In a fatal crash, per 1,000 vehicles], KEEPFILTERS(fact_vehicle[vehicle_age_band] <> \"Unknown\"))", one)], gz=True)
table("fact_traffic", "area_code:s traffic_date:d billion_miles:n area_crashes:i area_fatal:i", [
    ("Traffic (billion miles)", "SUM(fact_traffic[billion_miles])", one),
    ("Crashes per billion miles", "DIVIDE(SUM(fact_traffic[area_crashes]), [Traffic (billion miles)])", int_),
    ("Fatal crashes per billion miles", "DIVIDE(SUM(fact_traffic[area_fatal]), [Traffic (billion miles)])", one)])
table("wales_20mph", "month_start:d nation:s roads:s month_crashes:i rolling_crashes:i crash_index:n", [
    ("Index, 20 and 30 mph roads", "CALCULATE(AVERAGE(wales_20mph[crash_index]), wales_20mph[roads] = \"20 and 30 mph roads\")", one),
    ("Index, faster roads", "CALCULATE(AVERAGE(wales_20mph[crash_index]), wales_20mph[roads] = \"Faster roads\")", one),
    ("Wales crashes, 20 and 30 mph roads", "CALCULATE(SUM(wales_20mph[month_crashes]), wales_20mph[roads] = \"20 and 30 mph roads\", wales_20mph[nation] = \"Wales\")", int_)])
table("risk_factors", "factor:s factor_group:s compared_with:s crashes:i odds_ratio:n low_95:n high_95:n", [
    ("Odds compared", "AVERAGE(risk_factors[odds_ratio])", "0.00"), ("Low (95%)", "AVERAGE(risk_factors[low_95])", "0.00"), ("High (95%)", "AVERAGE(risk_factors[high_95])", "0.00"),
    ("Crashes with this factor", "SUM(risk_factors[crashes])", int_), ("Risk colour", "IF([Low (95%)] > 1, \"#C8322F\", IF([High (95%)] < 1, \"#257DE0\", \"#9AA3AF\"))", None)])
table("cleaning_log", "source:s field:s total_rows:i missing_before:i still_missing:i fixed:i pct_missing_before:n pct_missing_after:n method:s", [
    ("Missing before %", "AVERAGE(cleaning_log[pct_missing_before])", one), ("Missing after %", "AVERAGE(cleaning_log[pct_missing_after])", one),
    ("Gaps before", "SUM(cleaning_log[missing_before])", int_), ("Still missing", "SUM(cleaning_log[still_missing])", int_)])
table("fill_test", "field:s actual:s tested:i pct_right:n", [("Correct %", "AVERAGE(fill_test[pct_right])", one), ("Crashes tested", "SUM(fill_test[tested])", int_)])

rel = [("fact_collision.crash_date", "dim_date.date"), ("fact_collision.area_code", "dim_area.area_code"), ("fact_collision.road_key", "dim_road.road_key"),
       ("fact_collision.conditions_key", "dim_conditions.conditions_key"), ("fact_collision.grid_key", "dim_grid.grid_key"), ("fact_casualty.collision_id", "fact_collision.collision_id"),
       ("fact_vehicle.collision_id", "fact_collision.collision_id"), ("fact_traffic.traffic_date", "dim_date.date"), ("fact_traffic.area_code", "dim_area.area_code")]
w(f"{m}/definition/relationships.tmdl", "\n".join(f"relationship {uuid.uuid5(uuid.NAMESPACE_URL, a + b)}\n\tfromColumn: {a}\n\ttoColumn: {b}\n" for a, b in rel))
w(f"{m}/definition/model.tmdl", "model Model\n\tculture: en-GB\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\n" + "".join(f"ref table {p.stem}\n" for p in sorted((root / m / "definition/tables").glob("*.tmdl"))))

# ---------- theme ----------
solid = lambda c: {"solid": {"color": c}}
theme = {"name": "RoadCrashes", "dataColors": [BLUE, RED, "#00B894", "#F2A600", "#6A4CE2", "#F47230", "#008A17", "#EE7FAC"], "background": "#FFFFFF", "foreground": INK, "tableAccent": BLUE,
         "textClasses": {"callout": {"fontSize": 24, "fontFace": "Segoe UI Semibold", "color": INK}, "title": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": INK},
                         "header": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": INK}, "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": INK}},
         "visualStyles": {"*": {"*": {"background": [{"show": True, "color": solid("#FFFFFF"), "transparency": 0}], "border": [{"show": True, "color": solid("#DDE2EA"), "radius": 8}],
                                      "title": [{"show": True, "fontColor": solid(INK), "fontSize": 12, "fontFamily": "Segoe UI Semibold"}],
                                      "categoryAxis": [{"showAxisTitle": False, "labelColor": solid(INK)}], "valueAxis": [{"showAxisTitle": False, "gridlineColor": solid("#E6E9EE"), "labelColor": solid(MUTED)}]}},
                          "page": {"*": {"background": [{"color": solid(GREY), "transparency": 0}]}}}}
base = json.loads((top / "scripts/base_theme.json").read_text())
w(f"{r}/StaticResources/SharedResources/BaseThemes/CY24SU10.json", base)
w(f"{r}/StaticResources/RegisteredResources/RoadCrashes.json", theme)
w(f"{r}/definition.pbir", {"$schema": S+"item/report/definitionProperties/2.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": f"../{m}"}}})
w(f"{r}/definition/version.json", {"$schema": S+"item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
w(f"{r}/definition/report.json", {"$schema": S+"item/report/definition/report/1.3.0/schema.json", "layoutOptimization": "None",
  "themeCollection": {"baseTheme": {"name": "CY24SU10", "reportVersionAtImport": "5.61", "type": "SharedResources"}, "customTheme": {"name": "RoadCrashes.json", "reportVersionAtImport": "5.61", "type": "RegisteredResources"}},
  "resourcePackages": [{"name": "SharedResources", "type": "SharedResources", "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}]},
                       {"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "RoadCrashes.json", "path": "RoadCrashes.json", "type": "CustomTheme"}]}]})

# ---------- pages ----------
def lit(v): return {"expr": {"Literal": {"Value": v}}}
def txt(v): return lit("'" + v.replace("'", "''") + "'")
def hexc(c): return {"solid": {"color": txt(c)}}
def fx(e, p): return {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": e}}, "Property": p}}}}}
EVERY = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}
def field(spec):  # "table.column" or "table!Measure"
    e, p = spec.split("!") if "!" in spec else spec.split(".")
    return {("Measure" if "!" in spec else "Column"): {"Expression": {"SourceRef": {"Entity": e}}, "Property": p}}
def proj(spec, name=None):
    d = {"field": field(spec), "queryRef": spec.replace("!", "."), "nativeQueryRef": spec.replace("!", ".").split(".", 1)[1]}
    return d | ({"displayName": name} if name else {})
page, count, pages = None, 0, []
def new_page(name, title, line, slicers=True):
    global page, count
    page, count = name, 0; pages.append(name)
    w(f"{r}/definition/pages/{name}/page.json", {"$schema": S+"item/report/definition/page/1.0.0/schema.json", "name": name, "displayName": title, "displayOption": "FitToPage", "width": 1280, "height": 720})
    text(0, 0, 1280, 74, [(title, "20pt", "#FFFFFF", True), (line, "11pt", "#D6DEEC", False)], NAVY)
    if slicers:
        for x, f, t in ((880, "dim_date.year", "Year"), (1072, "dim_area.region", "Region")):
            put("slicer", x, 6, 184, 62, t, {"Values": [f]}, objects={"data": [{"properties": {"mode": txt("Dropdown")}}], "header": [{"properties": {"show": lit("false")}}]},
                extra={"syncGroup": {"groupName": t, "fieldChanges": True, "filterChanges": True}})
def container(x, y, wd, ht, visual):
    global count
    count += 1; name = f"{page}{count:02d}"
    w(f"{r}/definition/pages/{page}/visuals/{name}/visual.json", {"$schema": S+"item/report/definition/visualContainer/2.0.0/schema.json", "name": name,
      "position": {"x": x, "y": y, "width": wd, "height": ht, "z": count * 100, "tabOrder": count * 100}, "visual": visual | {"drillFilterOtherVisuals": True}})
def text(x, y, wd, ht, runs, fill="#FFFFFF"):
    paras = [{"textRuns": [{"value": v, "textStyle": {"fontSize": s, "color": c, "fontFamily": "Segoe UI"} | ({"fontWeight": "bold"} if b else {})}]} for v, s, c, b in runs]
    container(x, y, wd, ht, {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paras}}]},
              "visualContainerObjects": {"title": [{"properties": {"show": lit("false")}}], "border": [{"properties": {"show": lit("false" if fill == NAVY else "true")}}],
                                         "background": [{"properties": {"show": lit("true"), "color": hexc(fill), "transparency": lit("0D")}}]}})
def note(x, y, wd, ht, head, *lines): text(x, y, wd, ht, [(head, "12pt", INK, True)] + [(l, "10.5pt", INK, False) for l in lines])
def put(kind, x, y, wd, ht, title, roles, sort=None, objects=None, extra=None):
    q = {"queryState": {k: {"projections": [proj(*v) if isinstance(v, tuple) else proj(v) for v in vs]} for k, vs in roles.items()}}
    if sort: q["sortDefinition"] = {"sort": [{"field": field(sort[1:]), "direction": "Descending" if sort[0] == "-" else "Ascending"}]}
    container(x, y, wd, ht, {"visualType": kind, "query": q} | ({"objects": objects} if objects else {}) | {"visualContainerObjects": {"title": [{"properties": {"show": lit("true"), "text": txt(title), "fontColor": hexc(INK)}}]}} | (extra or {}))
def cards(items, y=84, ht=88):
    wd = (1280 - 40 - 12 * (len(items) - 1)) / len(items)
    for i, (f, t) in enumerate(items):
        put("card", round(20 + i * (wd + 12)), y, round(wd), ht, t, {"Values": [f]}, objects={"categoryLabels": [{"properties": {"show": lit("false")}}],
            "labels": [{"properties": {"fontSize": lit("24D"), "color": hexc(INK), "labelDisplayUnits": lit("1D")}}]})
def chart(kind, x, y, wd, ht, title, cat, vals, sort=None, color=BLUE, legend=None, labels=True, categorical=False, colors=None):
    vals = [vals] if isinstance(vals, (str, tuple)) else vals
    roles = {"Category": [cat], "Y": vals} | ({"Series": [legend]} if legend else {})
    ob = {"legend": [{"properties": {"show": lit("true" if legend or len(vals) > 1 else "false"), "position": txt("Top")}}], "labels": [{"properties": {"show": lit("true" if labels else "false")}}]}
    if color and not legend and len(vals) == 1: ob["dataPoint"] = [{"properties": {"defaultColor": hexc(color)}}]
    if colors: ob["dataPoint"] = [{"properties": {"fill": colors}, "selector": EVERY}]
    if categorical: ob["categoryAxis"] = [{"properties": {"axisType": txt("Categorical")}}]
    put(kind, x, y, wd, ht, title, roles, sort, ob)
def heat(x, y, wd, ht, title, rows, cols, value, colour):
    ref = value.replace("!", ".")
    put("pivotTable", x, y, wd, ht, title, {"Rows": [rows], "Columns": [cols], "Values": [value]}, objects={
        "values": [{"properties": {"backColor": fx(*colour.split("!"))}, "selector": EVERY | {"metadata": ref}}],
        "subTotals": [{"properties": {"rowSubtotals": lit("false"), "columnSubtotals": lit("false")}}]})
C, K, V = "fact_collision", "fact_casualty", "fact_vehicle"
BAR, COL, LINE = "clusteredBarChart", "clusteredColumnChart", "lineChart"
FATAL = f"{C}!Fatal per 1,000 crashes"

new_page("overview", "What makes road crashes deadly?", "Every injury crash reported to police in Great Britain, 2021 to 2025. Source: Department for Transport.")
cards([(f"{C}!Total crashes", "Crashes"), (f"{K}!Total casualties", "People hurt"), (f"{K}!Seriously hurt", "Seriously hurt (adjusted)"), (f"{K}!Deaths", "Deaths"), (FATAL, "Fatal crashes per 1,000")])
chart(LINE, 20, 184, 780, 250, "Deaths in the last 12 months", "dim_date.month_start", f"{K}!Deaths in last 12 months", color=RED, labels=False)
chart(BAR, 812, 184, 448, 250, "Share of people hurt and share of deaths", f"{K}.road_user", [f"{K}!Share of casualties", f"{K}!Share of deaths"], f"-{K}!Share of deaths")
put("tableEx", 20, 446, 500, 256, "Year by year", {"Values": [("dim_date.year", "Year"), (f"{C}!Total crashes", "Crashes"), (f"{C}!Crashes change", "Change"), (f"{K}!Deaths", "Deaths"), (f"{K}!Deaths change", "Change in deaths"), (f"{K}!Seriously hurt", "Seriously hurt")]})
chart(COL, 532, 446, 360, 256, "Crashes by month of the year", "dim_date.month_name", f"{C}!Total crashes", labels=False)
note(904, 446, 356, 256, "What stands out", "Pedestrians and motorcyclists are 27% of people hurt but 45% of deaths.", "Rural 60 mph roads have 12% of crashes and 31% of fatal crashes.", "Deaths rose to 1,711 in 2022 and were 1,538 in 2025, about the same as 2021.", "These lines cover all years and areas and don't change with the filters.")

new_page("when", "When crashes happen and when they kill", "Late afternoon is the busiest time. The hours after midnight are the deadliest.")
heat(20, 84, 1240, 290, "Fatal crashes per 1,000 crashes, by day and hour (darker is deadlier)", "dim_date.weekday", f"{C}.crash_hour", FATAL, f"{C}!Heat colour")
chart(COL, 20, 386, 612, 316, "Number of crashes by hour", f"{C}.crash_hour", f"{C}!Total crashes", labels=False, categorical=True)
chart(LINE, 644, 386, 616, 316, "Fatal crashes per 1,000 crashes, by hour", f"{C}.crash_hour", FATAL, color=RED, labels=False, categorical=True)

new_page("where", "Where crashes happen", "Cities have the most crashes. Per mile driven, the highest fatal rates are mostly in rural areas.")
axis = lambda a, b: [{"properties": {"show": lit("false"), "start": lit(f"{a}D"), "end": lit(f"{b}D"), "gridlineShow": lit("false")}}]
put("scatterChart", 20, 84, 400, 618, "Crashes in each 10 km square (darker is more)", {"Category": ["dim_grid.grid_key"], "X": ["dim_grid!Km east"], "Y": ["dim_grid!Km north"]}, objects={
    "dataPoint": [{"properties": {"fill": fx(C, "Map colour")}, "selector": EVERY}], "categoryAxis": axis(40, 680), "valueAxis": axis(0, 1220),
    "bubbles": [{"properties": {"bubbleSize": lit("-22L")}}], "legend": [{"properties": {"show": lit("false")}}]})
chart(BAR, 432, 84, 408, 300, "Crashes per billion vehicle miles", "dim_area.region", "fact_traffic!Crashes per billion miles", "-fact_traffic!Crashes per billion miles")
chart(BAR, 852, 84, 408, 300, "Fatal crashes per billion vehicle miles", "dim_area.region", "fact_traffic!Fatal crashes per billion miles", "-fact_traffic!Fatal crashes per billion miles", color=RED)
put("tableEx", 432, 396, 828, 306, "Every area (areas with little traffic jump around a lot)", {"Values": [("dim_area.area", "Area"), ("dim_area.region", "Region"), (f"{C}!Total crashes", "Crashes"), (f"{C}!Fatal crashes", "Fatal"), ("fact_traffic!Traffic (billion miles)", "Billion miles"),
    ("fact_traffic!Crashes per billion miles", "Crashes per billion miles"), ("fact_traffic!Fatal crashes per billion miles", "Fatal per billion miles")]}, f"-{C}!Total crashes")

new_page("roads", "Roads and conditions", "Fast rural roads and roads without lights are the deadliest. Crashes in the rain are about as deadly as crashes in fine weather.")
chart(COL, 20, 84, 420, 300, "Fatal crashes per 1,000 crashes, by speed limit", "dim_road.speed_limit", FATAL, color=RED, categorical=True)
heat(452, 84, 420, 146, "Fatal per 1,000 crashes: speed limit and area", "dim_road.urban_rural", "dim_road.speed_limit", FATAL, f"{C}!Heat colour")
chart("hundredPercentStackedBarChart", 452, 242, 420, 142, "Fatal crashes: rural and urban by speed limit", "dim_road.speed_limit", f"{C}!Fatal crashes", legend="dim_road.urban_rural", labels=False, categorical=True)
chart(BAR, 884, 84, 376, 300, "Fatal per 1,000 crashes, by light", "dim_conditions.light", f"{C}!Fatal per 1,000 (known light)", f"-{C}!Fatal per 1,000 (known light)", color=RED)
chart(BAR, 20, 396, 420, 306, "Fatal per 1,000 crashes, by weather", "dim_conditions.weather", f"{C}!Fatal per 1,000 (known conditions)", f"-{C}!Fatal per 1,000 (known conditions)", color=RED)
chart(BAR, 452, 396, 420, 306, "Fatal per 1,000 crashes, by junction (2021 to 2023)", "dim_road.junction", f"{C}!Fatal per 1,000 (2021 to 2023)", f"-{C}!Fatal per 1,000 (2021 to 2023)", color=RED)
chart(BAR, 884, 396, 376, 306, "Share of crashes and fatal crashes, by road class", "dim_road.road_class", [f"{C}!Share of crashes", f"{C}!Share of fatal crashes"], f"-{C}!Share of crashes")

new_page("people", "Who gets hurt and who dies", "Older people, motorcyclists and pedestrians are far more likely to die once they are in a crash.")
chart(BAR, 20, 84, 400, 300, "Deaths per 1,000 people hurt", f"{K}.road_user", f"{K}!Deaths per 1,000 casualties", f"-{K}!Deaths per 1,000 casualties", color=RED)
chart("columnChart", 432, 84, 520, 300, "Deaths by age and sex", f"{K}.age_band", f"{K}!Deaths", legend=f"{K}.sex", labels=False)
chart("donutChart", 964, 84, 296, 300, "Deaths: driver, passenger or pedestrian", f"{K}.casualty_class", f"{K}!Deaths", color=None)
chart(COL, 20, 396, 612, 306, "People hurt by how deprived their home area is (1 = most deprived tenth, England)", f"{K}.deprivation_decile", f"{K}!Casualties in England by home area", categorical=True)
chart(COL, 644, 396, 616, 306, "Deaths per 1,000 people hurt, by age", f"{K}.age_band", f"{K}!Deaths per 1,000 casualties", color=RED)

new_page("vehicles", "Vehicles and drivers", "Lorries are in few crashes, but the crashes they are in kill more often.")
chart(BAR, 20, 84, 410, 300, "Vehicles in crashes", f"{V}.vehicle_type", f"{V}!Total vehicles", f"-{V}!Total vehicles")
chart(BAR, 442, 84, 410, 300, "In a fatal crash, per 1,000 vehicles", f"{V}.vehicle_type", f"{V}!In a fatal crash, per 1,000 vehicles", f"-{V}!In a fatal crash, per 1,000 vehicles", color=RED)
chart(COL, 864, 84, 396, 300, "In a fatal crash, per 1,000 drivers, by age", f"{V}.driver_age_band", f"{V}!Per 1,000 drivers (known age)", color=RED)
put("treemap", 20, 396, 832, 306, "What vehicles in fatal crashes were doing", {"Group": [f"{V}.manoeuvre"], "Values": [f"{V}!Vehicles in fatal crashes"]})
chart(BAR, 864, 396, 396, 306, "In a fatal crash, per 1,000 vehicles, by vehicle age", f"{V}.vehicle_age_band", f"{V}!Per 1,000 (known vehicle age)", f"+{V}.vehicle_age_band", color=RED)

new_page("wales", "Did 20 mph work in Wales?", "On 17 September 2023 the default limit on built-up roads in Wales went from 30 to 20 mph. England did not change.", slicers=False)
chart(LINE, 20, 84, 800, 300, "20 and 30 mph roads: crashes in the last 12 months (100 = just before the change)", "wales_20mph.month_start", "wales_20mph!Index, 20 and 30 mph roads", legend="wales_20mph.nation", labels=False)
chart(LINE, 20, 396, 800, 306, "Faster roads: crashes in the last 12 months (100 = just before the change)", "wales_20mph.month_start", "wales_20mph!Index, faster roads", legend="wales_20mph.nation", labels=False)
note(832, 84, 428, 300, "The answer", "In the first year, crashes on 20 and 30 mph roads fell 21.4% in Wales and 3.9% in England.", "After allowing for the change in England, that is about 18% fewer crashes in Wales (95% range: 12% to 24%).", "On faster roads Wales fell 2.9% and England 2.0%, so the drop is specific to the slower roads.", "This is strong evidence but not proof. Traffic or crash reporting may have changed too.")
chart(COL, 832, 396, 428, 306, "Wales: crashes each month on 20 and 30 mph roads", "wales_20mph.month_start", "wales_20mph!Wales crashes, 20 and 30 mph roads", labels=False)

new_page("risk", "What makes a crash deadly, other things equal", "A logistic regression on every crash. It separates factors that usually come together, like night, speed and rural roads.", slicers=False)
chart(BAR, 20, 84, 720, 618, "Odds that a crash is fatal (1 = no difference, 2 = double the odds)", "risk_factors.factor", "risk_factors!Odds compared", "-risk_factors!Odds compared", colors=fx("risk_factors", "Risk colour"))
note(752, 84, 508, 250, "How to read this", "Red raises the odds that a crash is fatal, blue lowers them, grey shows no clear difference.", "A crash on a 60 mph road has 3.8 times the odds of being fatal of one on a 30 mph road with the same light, weather, people and vehicles.", "Fog looks deadly on its own (28 per 1,000), but not once speed and road type are counted.", "The model compares crashes that happened. It can't say how likely a crash is to happen.")
put("tableEx", 752, 346, 508, 356, "The numbers behind the chart", {"Values": [("risk_factors.factor", "Factor"), ("risk_factors.compared_with", "Compared with"), ("risk_factors!Odds compared", "Odds"), ("risk_factors!Low (95%)", "Low"), ("risk_factors!High (95%)", "High")]}, "-risk_factors!Odds compared")

new_page("cleaning", "How the data was cleaned", "Gaps were filled only where other records give good evidence. Everything else stays marked as unknown.", slicers=False)
chart(BAR, 20, 84, 500, 618, "Missing values before and after cleaning (% of rows)", "cleaning_log.field", ["cleaning_log!Missing before %", "cleaning_log!Missing after %"], "-cleaning_log!Missing before %")
put("tableEx", 532, 84, 728, 330, "What was done to each field", {"Values": [("cleaning_log.field", "Field"), ("cleaning_log!Gaps before", "Missing before"), ("cleaning_log!Still missing", "Still missing"), ("cleaning_log.method", "How it was handled")]}, "-cleaning_log!Gaps before")
put("tableEx", 532, 426, 380, 276, "Testing the weather and road surface rule", {"Values": [("fill_test.field", "Field"), ("fill_test.actual", "Recorded value"), ("fill_test!Crashes tested", "Tested"), ("fill_test!Correct %", "Correct %")]})
note(924, 426, 336, 276, "How good is the filling?", "The rule was tested on crashes where the answer was already known.", "It gets 92% of weather and 94% of road surfaces right.", "Most days are fine and dry, so part of that is easy. It almost never spots fog, for example.", "Ages and sexes were never guessed.")
w(f"{r}/definition/pages/pages.json", {"$schema": S+"item/report/definition/pagesMetadata/1.0.0/schema.json", "pageOrder": pages, "activePageName": pages[0]})
