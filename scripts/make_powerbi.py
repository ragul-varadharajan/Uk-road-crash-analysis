"""Writes the Power BI project: a star schema with DAX measures, a dark theme and nine report pages."""
import base64, json, pathlib, re, shutil, uuid
import numpy as np
from PIL import Image
top = pathlib.Path(__file__).resolve().parents[1]; root = top / "powerbi"; N = "RoadCrashes"
RAW = "https://raw.githubusercontent.com/ragul-varadharajan/uk-road-crash-analysis/main/data/model/"
S = "https://developer.microsoft.com/json-schemas/fabric/"
INK, MUTED, PANEL, EDGE = "#EAF0FF", "#9FB0D8", "#151B3D", "#2A3466"
BLUE, RED, AMBER, TEAL, VIOLET = "#2F9BEA", "#F2506E", "#C98A0A", "#18AE93", "#9A7BF5"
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

def bins(value, steps, last): return "VAR v = " + value + " RETURN SWITCH(TRUE(), ISBLANK(v), \"#151B3D\", " + ", ".join(f'v < {a}, "{c}"' for a, c in steps) + f', "{last}")'
HEAT = [(8, "#262048"), (12, "#43285C"), (18, "#6C3069"), (25, "#9A3A70"), (35, "#C44672")]
def versus(measure, up_is_bad=True):
    """Text and colour for the change between the latest year picked and the year before it."""
    v = (f"VAR y = MAX(dim_date[year]) VAR cur = CALCULATE([{measure}], REMOVEFILTERS(dim_date), dim_date[year] = y) "
         f"VAR prev = CALCULATE([{measure}], REMOVEFILTERS(dim_date), dim_date[year] = y - 1) RETURN ")
    return [(f"{measure}, change", v + 'IF(ISBLANK(prev), "First year of data", FORMAT(DIVIDE(cur - prev, prev), "+0.0%;-0.0%;0.0%") & " on " & (y - 1))', None),
            (f"{measure}, colour", v + 'IF(ISBLANK(prev), "#9FB0D8", IF(cur > prev, "#FF8094", "#3CD3B4"))', None)]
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
    ("Heat colour", bins("[Fatal per 1,000 crashes]", HEAT, "#F2506E"), None),
    ("Map colour", bins("[Total crashes]", [(20, "#27478A"), (100, "#2F6FC0"), (400, "#2F9BEA"), (1500, "#7FD0FF")], "#F4FBFF"), None), *versus("Total crashes"), *versus("Fatal per 1,000 crashes")], gz=True)
table("fact_casualty", "collision_id:i severity:i casualty_class:s road_user:s road_group:s sex:s age_band:s deprivation_decile:i adj_serious:n", [
    ("Total casualties", "COUNTROWS(fact_casualty)", int_),
    ("Deaths", "CALCULATE([Total casualties], fact_casualty[severity] = 1)", int_),
    ("Seriously hurt", "SUM(fact_casualty[adj_serious])", int_),
    ("Deaths per 1,000 casualties", "DIVIDE([Deaths], [Total casualties]) * 1000", one),
    ("Deaths change", "VAR prev = CALCULATE([Deaths], SAMEPERIODLASTYEAR(dim_date[date])) RETURN IF(HASONEVALUE(dim_date[year]), DIVIDE([Deaths] - prev, prev))", "+0.0%;-0.0%;0.0%"),
    ("Deaths in last 12 months", "VAR d = MAX(dim_date[date]) RETURN IF(d >= DATE(2021, 12, 31), CALCULATE([Deaths], DATESINPERIOD(dim_date[date], d, -12, MONTH)))", int_),
    ("Share of casualties", "DIVIDE([Total casualties], CALCULATE([Total casualties], ALLSELECTED(fact_casualty[road_user])))", pct),
    ("Share of deaths", "DIVIDE([Deaths], CALCULATE([Deaths], ALLSELECTED(fact_casualty[road_user])))", pct),
    ("Casualties in England by home area", "CALCULATE([Total casualties], KEEPFILTERS(dim_area[nation] = \"England\"), KEEPFILTERS(NOT ISBLANK(fact_casualty[deprivation_decile])))", int_),
    *versus("Total casualties"), *versus("Seriously hurt"), *versus("Deaths")], gz=True)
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
    ("Crashes with this factor", "SUM(risk_factors[crashes])", int_), ("Risk colour", "IF([Low (95%)] > 1, \"#F2506E\", IF([High (95%)] < 1, \"#2F9BEA\", \"#9AA3AF\"))", None)])
table("cleaning_log", "source:s field:s total_rows:i missing_before:i still_missing:i fixed:i pct_missing_before:n pct_missing_after:n method:s", [
    ("Missing before %", "AVERAGE(cleaning_log[pct_missing_before])", one), ("Missing after %", "AVERAGE(cleaning_log[pct_missing_after])", one),
    ("Gaps before", "SUM(cleaning_log[missing_before])", int_), ("Still missing", "SUM(cleaning_log[still_missing])", int_)])
table("fill_test", "field:s actual:s tested:i pct_right:n", [("Correct %", "AVERAGE(fill_test[pct_right])", one), ("Crashes tested", "SUM(fill_test[tested])", int_)])

rel = [("fact_collision.crash_date", "dim_date.date"), ("fact_collision.area_code", "dim_area.area_code"), ("fact_collision.road_key", "dim_road.road_key"),
       ("fact_collision.conditions_key", "dim_conditions.conditions_key"), ("fact_collision.grid_key", "dim_grid.grid_key"), ("fact_casualty.collision_id", "fact_collision.collision_id"),
       ("fact_vehicle.collision_id", "fact_collision.collision_id"), ("fact_traffic.traffic_date", "dim_date.date"), ("fact_traffic.area_code", "dim_area.area_code")]
w(f"{m}/definition/relationships.tmdl", "\n".join(f"relationship {uuid.uuid5(uuid.NAMESPACE_URL, a + b)}\n\tfromColumn: {a}\n\ttoColumn: {b}\n" for a, b in rel))
w(f"{m}/definition/model.tmdl", "model Model\n\tculture: en-GB\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\n\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n" + "".join(f"ref table {p.stem}\n" for p in sorted((root / m / "definition/tables").glob("*.tmdl"))))

# ---------- theme ----------
solid = lambda c: {"solid": {"color": c}}
semi = "Segoe UI Semibold"
theme = {"name": "RoadCrashesDark", "dataColors": [BLUE, RED, AMBER, TEAL, VIOLET, "#E07BB5", "#7FD0FF", "#8A97BD"], "background": PANEL, "foreground": INK, "tableAccent": BLUE,
  "backgroundLight": "#1C2450", "foregroundNeutralSecondary": MUTED, "foregroundNeutralTertiary": MUTED, "backgroundNeutral": EDGE,
  "textClasses": {"callout": {"fontSize": 22, "fontFace": semi, "color": INK}, "title": {"fontSize": 12, "fontFace": semi, "color": INK},
                  "header": {"fontSize": 11, "fontFace": semi, "color": INK}, "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": INK}},
  "visualStyles": {
    "*": {"*": {"background": [{"show": True, "color": solid(PANEL), "transparency": 8}], "border": [{"show": True, "color": solid(EDGE), "radius": 10}],
                "title": [{"show": True, "fontColor": solid(INK), "fontSize": 12, "fontFamily": semi}], "legend": [{"labelColor": solid(INK), "fontSize": 10}], "labels": [{"color": solid(INK), "fontSize": 10}],
                "categoryAxis": [{"showAxisTitle": False, "labelColor": solid(INK), "gridlineShow": False}], "valueAxis": [{"showAxisTitle": False, "gridlineColor": solid(EDGE), "labelColor": solid(MUTED)}]}},
    "slicer": {"*": {"items": [{"fontColor": solid(INK), "background": solid("#1C2450"), "textSize": 10}]}},
    **{k: {"*": {"grid": [{"gridHorizontal": True, "gridHorizontalColor": solid(EDGE), "outlineColor": solid(EDGE), "rowPadding": 4}],
                 "columnHeaders": [{"fontColor": solid("#7FD0FF"), "backColor": solid(PANEL), "fontFamily": semi}], "rowHeaders": [{"fontColor": solid(INK), "backColor": solid(PANEL)}],
                 "values": [{"fontColorPrimary": solid(INK), "backColorPrimary": solid(PANEL), "fontColorSecondary": solid(INK), "backColorSecondary": solid("#1A2149")}],
                 "total": [{"fontColor": solid(INK), "backColor": solid("#1C2450")}]}} for k in ("tableEx", "pivotTable")}}}
PAGES = ["overview", "when", "where", "roads", "people", "vehicles", "wales", "risk", "cleaning"]
base = json.loads((top / "scripts/base_theme.json").read_text()); res = root / r / "StaticResources/RegisteredResources"
w(f"{r}/StaticResources/SharedResources/BaseThemes/CY24SU10.json", base)
w(f"{r}/StaticResources/RegisteredResources/RoadCrashesDark.json", theme)
# Background: a dark gradient with two soft glows and a strip for the menu
yy, xx = np.mgrid[0:810, 0:1440]; rgb = lambda h: np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], float)
mix = lambda a, b, t: a * (1 - t[..., None]) + b * t[..., None]
bg = mix(rgb("#0B1030") + np.zeros((810, 1440, 3)), rgb("#10163A"), (xx / 1440 + yy / 810) / 2)
for cx, cy, rx, ry, c in ((1325, -40, 620, 430, "#3A2468"), (650, 890, 720, 520, "#123A63")):
    bg = mix(bg, rgb(c), np.clip(1 - np.hypot((xx - cx) / rx, (yy - cy) / ry), 0, 1))
bg[:, :180] = mix(np.broadcast_to(rgb("#1A2152"), (810, 180, 3)), rgb("#11173C"), yy[:, :180] / 810); bg[:, 179:181] = rgb(EDGE)
Image.fromarray(bg.astype("uint8")).save(res / "background.jpg", quality=95)
w(f"{r}/definition.pbir", {"$schema": S+"item/report/definitionProperties/2.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": f"../{m}"}}})
w(f"{r}/definition/version.json", {"$schema": S+"item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
w(f"{r}/definition/report.json", {"$schema": S+"item/report/definition/report/1.3.0/schema.json", "layoutOptimization": "None",
  "themeCollection": {"baseTheme": {"name": "CY24SU10", "reportVersionAtImport": "5.61", "type": "SharedResources"}, "customTheme": {"name": "RoadCrashesDark.json", "reportVersionAtImport": "5.61", "type": "RegisteredResources"}},
  "resourcePackages": [{"name": "SharedResources", "type": "SharedResources", "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}]},
                       {"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "RoadCrashesDark.json", "path": "RoadCrashesDark.json", "type": "CustomTheme"}]
                        + [{"name": "background.jpg", "path": "background.jpg", "type": "Image"}]}]})

# ---------- pages: 1440 x 810, a 180 wide menu, then a 12 column grid ----------
def lit(v): return {"expr": {"Literal": {"Value": v}}}
def txt(v): return lit("'" + v.replace("'", "''") + "'")
def hexc(c): return {"solid": {"color": txt(c)}}
def fx(spec):
    e, p = spec.split("!"); return {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": e}}, "Property": p}}}}}
ON, OFF = lit("true"), lit("false")
HIDE = [{"properties": {"show": OFF}}]
NOPAD = [{"properties": {k: lit("0D") for k in ("top", "bottom", "left", "right")}}]
CLEAR = {"title": HIDE, "background": HIDE, "border": HIDE, "visualHeader": HIDE}
EVERY = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}
def at(col, span): return round(196 + col * 1240 / 12), round(span * 1240 / 12 - 12)
def field(spec):  # "table.column" or "table!Measure"
    e, p = spec.split("!") if "!" in spec else spec.split(".")
    return {("Measure" if "!" in spec else "Column"): {"Expression": {"SourceRef": {"Entity": e}}, "Property": p}}
def proj(spec, name=None):
    d = {"field": field(spec), "queryRef": spec.replace("!", "."), "nativeQueryRef": spec.replace("!", ".").split(".", 1)[1]}
    return d | ({"displayName": name} if name else {})
page, count = None, 0
def container(x, y, wd, ht, visual):
    global count
    count += 1; name = f"{page}{count:02d}"
    w(f"{r}/definition/pages/{page}/visuals/{name}/visual.json", {"$schema": S+"item/report/definition/visualContainer/2.0.0/schema.json", "name": name,
      "position": {"x": x, "y": y, "width": wd, "height": ht, "z": count * 100, "tabOrder": count * 100}, "visual": visual | {"drillFilterOtherVisuals": True}})
def text(x, y, wd, ht, runs, clear=False):
    paras = [{"textRuns": [{"value": v, "textStyle": {"fontSize": s, "color": c, "fontFamily": semi if b else "Segoe UI"}}]} for v, s, c, b in runs]
    container(x, y, wd, ht, {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paras}}]}, "visualContainerObjects": CLEAR if clear else {"title": HIDE}})
MENU = dict(zip(PAGES, [("Overview", "layout-dashboard"), ("When", "clock"), ("Where", "map-pin"), ("Roads", "route"), ("People", "users"), ("Vehicles", "car"), ("Wales 20 mph", "gauge"), ("Risk factors", "triangle-alert"), ("Data cleaning", "sparkles")]))
def icon(name, x, y, size, color):  # icons are from Lucide (ISC licence)
    body = re.search(r"<svg.*?>(.*)</svg>", (top / f"scripts/icons/{name}.svg").read_text(), re.S)[1]
    return f'<g transform="translate({x} {y}) scale({size / 24})" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{body}</g>'
def label(x, y, size, color, t, weight=400): return f'<text x="{x}" y="{y}" font-family="Segoe UI, sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}">{t}</text>'
def grad(a, b, d='x2="1" y2="1"'): return f'<defs><linearGradient id="g" x1="0" y1="0" {d}><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient><linearGradient id="h"><stop stop-color="#2F9BEA"/><stop offset="1" stop-color="#5A6DF0"/></linearGradient></defs>'
def picture(x, y, wd, ht, body):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{wd * 2}" height="{ht * 2}" viewBox="0 0 {wd} {ht}">{body}</svg>'
    container(x, y, wd, ht, {"visualType": "image", "objects": {"general": [{"properties": {"imageUrl": txt("data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode())}}]}, "visualContainerObjects": CLEAR | {"padding": NOPAD}})
def menu(active):
    out = grad(RED, VIOLET) + '<rect x="18" y="22" width="40" height="40" rx="12" fill="url(#g)"/>' + icon("car-front", 26, 30, 24, "#FFFFFF") + label(68, 39, 15, INK, "Road", 700) + label(68, 56, 15, INK, "crashes", 700)
    for i, (p, (t, ic)) in enumerate(MENU.items()):
        y, on = 104 + i * 52, p == active
        out += (f'<rect x="8" y="{y}" width="164" height="44" rx="10" fill="url(#h)"/>' if on else "") + icon(ic, 20, y + 12, 19, "#FFFFFF" if on else "#8FA3D6") + label(50, y + 27, 14, "#FFFFFF" if on else "#B9C6E8", t, 600 if on else 400)
    return out + "".join(label(18, 756 + i * 16, 10.5, MUTED, t) for i, t in enumerate(("Great Britain", "2021 to 2025", "Data: DfT, OGL v3.0")))
def note(c, s, y, ht, head, *lines): x, wd = at(c, s); text(x, y, wd, ht, [(head, "12pt", "#7FD0FF", True)] + [(l, "10.5pt", INK, False) for l in lines])
def stat(c, s, y, ht, big, small, color): x, wd = at(c, s); text(x, y, wd, ht, [(big, "24pt", color, True), (small, "10.5pt", INK, False)])
def query(roles, sort=None):
    q = {"queryState": {k: {"projections": [proj(*v) if isinstance(v, tuple) else proj(v) for v in vs]} for k, vs in roles.items()}}
    if sort: q["sortDefinition"] = {"sort": [{"field": field(sort[1:]), "direction": "Descending" if sort[0] == "-" else "Ascending"}]}
    return q
def raw(kind, x, y, wd, ht, roles, objects, box=CLEAR, sort=None, extra=None):
    container(x, y, wd, ht, {"visualType": kind, "query": query(roles, sort), "objects": objects, "visualContainerObjects": box} | (extra or {}))
NOTOTAL = {"total": [{"properties": {"totals": OFF}}]}
def put(kind, c, s, y, ht, title, roles, sort=None, objects=None):
    x, wd = at(c, s); raw(kind, x, y, wd, ht, roles, objects or {}, {"title": [{"properties": {"show": ON, "text": txt(title), "fontColor": hexc(INK)}}]}, sort)
def new_page(name, title, line, slicers=True):
    global page, count
    page, count = name, 0
    w(f"{r}/definition/pages/{name}/page.json", {"$schema": S+"item/report/definition/page/1.4.0/schema.json", "name": name, "displayName": title, "displayOption": "FitToPage", "width": 1440, "height": 810,
      "objects": {"background": [{"properties": {"image": {"image": {"name": txt("background.jpg"), "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": "background.jpg"}}}, "scaling": txt("Fit")}}, "transparency": lit("0D")}}]}})
    picture(0, 0, 180, 810, menu(name))
    for i, p in enumerate(PAGES):  # see-through buttons over the menu picture
        container(8, 104 + i * 52, 164, 44, {"visualType": "basicShape", "objects": {"general": [{"properties": {"shapeType": txt("rectangle")}}], "fill": [{"properties": {"show": OFF}}], "line": [{"properties": {"transparency": lit("100D")}}]},
          "visualContainerObjects": CLEAR | {"visualLink": [{"properties": {"show": ON, "type": txt("PageNavigation"), "navigationSection": txt(p)}}]}})
    text(190, 6, 700 if slicers else 1230, 78, [(title, "20pt", INK, True), (line, "10.5pt", MUTED, False)], clear=True)
    if slicers:
        items = [{"properties": {"fontColor": hexc(INK), "background": hexc("#1C2450"), "textSize": lit("10D")}}]
        raw("slicer", 900, 22, 316, 48, {"Values": ["dim_date.year"]}, {"data": [{"properties": {"mode": txt("Basic")}}], "general": [{"properties": {"orientation": lit("1D")}}], "header": HIDE, "items": items},
            extra={"syncGroup": {"groupName": "Year", "fieldChanges": True, "filterChanges": True}})
        raw("slicer", 1228, 4, 196, 80, {"Values": ["dim_area.region"]}, {"data": [{"properties": {"mode": txt("Dropdown")}}], "header": HIDE, "items": items},
            CLEAR | {"title": [{"properties": {"show": ON, "text": txt("Region"), "fontColor": hexc(MUTED), "fontSize": lit("10D")}}]}, extra={"syncGroup": {"groupName": "Region", "fieldChanges": True, "filterChanges": True}})
def kpis(items):
    for i, (measure, color, name, ic) in enumerate(items):
        x = 196 + i * 248
        picture(x, 92, 236, 164, grad("#1B2350", "#141A3B") + f'<rect x=".5" y=".5" width="235" height="163" rx="12" fill="url(#g)" stroke="{EDGE}"/><rect y="12" width="4" height="140" rx="2" fill="{color}"/>'
                + label(16, 26, 13, "#C6D2F0", name) + f'<rect x="192" y="10" width="34" height="34" rx="9" fill="{color}" fill-opacity=".2"/>' + icon(ic, 199.5, 17.5, 19, color))
        big = lambda size, col: {"categoryLabels": HIDE, "labels": [{"properties": {"fontSize": lit(f"{size}D"), "color": col, "labelDisplayUnits": lit("1D")}}]}
        raw("card", x + 6, 124, 118, 42, {"Values": [measure]}, big(20, hexc(INK)), CLEAR | {"padding": NOPAD})
        raw("card", x + 124, 136, 106, 30, {"Values": [measure + ", change"]}, big(10, fx(measure + ", colour")), CLEAR | {"padding": NOPAD})
        raw("lineChart", x + 8, 168, 222, 84, {"Category": ["dim_date.month_start"], "Y": [measure]}, {"categoryAxis": [{"properties": {"show": OFF}}], "valueAxis": [{"properties": {"show": OFF, "gridlineShow": OFF}}],
            "legend": HIDE, "labels": HIDE, "dataPoint": [{"properties": {"defaultColor": hexc(color)}}], "lineStyles": [{"properties": {"strokeWidth": lit("2L")}}]}, CLEAR | {"padding": NOPAD})
def chart(kind, c, s, y, ht, title, cat, vals, sort=None, color=BLUE, legend=None, labels=True, categorical=False, colors=None):
    vals = [vals] if isinstance(vals, (str, tuple)) else vals
    roles = {"Category": [cat], "Y": vals} | ({"Series": [legend]} if legend else {})
    ob = {"legend": [{"properties": {"show": ON if legend or len(vals) > 1 else OFF, "position": txt("Top"), "showTitle": OFF}}], "labels": [{"properties": {"show": ON if labels else OFF, "color": hexc(INK), "labelDisplayUnits": lit("1D")} | ({"fontSize": lit("8D")} if len(vals) > 1 else {})}]}
    if color and not legend and len(vals) == 1: ob["dataPoint"] = [{"properties": {"defaultColor": hexc(color)}}]
    if colors: ob["dataPoint"] = [{"properties": {"fill": colors}, "selector": EVERY}]
    ax = ({"axisType": txt("Categorical")} if categorical else {}) | ({"maxMarginFactor": lit("45L"), "innerPadding": lit("25L")} if "Bar" in kind else {})
    if ax: ob["categoryAxis"] = [{"properties": ax}]
    if kind == BAR and labels: ob["valueAxis"] = [{"properties": {"show": OFF, "gridlineShow": OFF}}]
    put(kind, c, s, y, ht, title, roles, sort, ob)
def donut(c, s, y, ht, title, cat, val):
    put("donutChart", c, s, y, ht, title, {"Category": [cat], "Y": [val]}, None, {"legend": [{"properties": {"show": ON, "position": txt("Top"), "showTitle": OFF}}], "labels": [{"properties": {"show": ON, "labelStyle": txt("Percent of total"), "color": hexc(INK)}}], "slices": [{"properties": {"innerRadiusRatio": lit("65L")}}]})
def heat(c, s, y, ht, title, rows, cols, value, colour, size=10):
    put("pivotTable", c, s, y, ht, title, {"Rows": [rows if isinstance(rows, tuple) else (rows, " ")], "Columns": [cols], "Values": [value]}, objects={
        "grid": [{"properties": {"rowPadding": lit("4L"), "textSize": lit(f"{size}D")}}],
        "values": [{"properties": {"fontSize": lit(f"{size}D")}}, {"properties": {"backColor": fx(colour)}, "selector": EVERY | {"metadata": value.replace("!", ".")}}], "subTotals": [{"properties": {"rowSubtotals": OFF, "columnSubtotals": OFF}}]})
C, K, V = "fact_collision", "fact_casualty", "fact_vehicle"
BAR, COL, LINE, AREA = "clusteredBarChart", "clusteredColumnChart", "lineChart", "areaChart"
FATAL = f"{C}!Fatal per 1,000 crashes"

new_page("overview", "What makes road crashes deadly?", "Every injury crash reported to police in Great Britain, 2021 to 2025. Source: Department for Transport.")
kpis([(f"{C}!Total crashes", BLUE, "Crashes", "car-front"), (f"{K}!Total casualties", VIOLET, "People hurt", "users"), (f"{K}!Seriously hurt", AMBER, "Seriously hurt", "ambulance"), (f"{K}!Deaths", RED, "Deaths", "heart-crack"), (FATAL, TEAL, "Fatal per 1,000", "siren")])
chart(LINE, 0, 5, 268, 258, "Deaths in the last 12 months", "dim_date.month_start", f"{K}!Deaths in last 12 months", color=RED, labels=False)
chart("ribbonChart", 5, 4, 268, 258, "Deaths each year, by how people were travelling", "dim_date.year", f"{K}!Deaths", legend=f"{K}.road_group", labels=False, categorical=True)
donut(9, 3, 268, 258, "Who was killed", f"{K}.casualty_class", f"{K}!Deaths")
chart(BAR, 0, 5, 538, 260, "Share of people hurt and share of deaths", f"{K}.road_user", [(f"{K}!Share of casualties", "Share of people hurt"), f"{K}!Share of deaths"], f"-{K}!Share of deaths")
put("tableEx", 5, 4, 538, 260, "Year by year", {"Values": [("dim_date.year", "Year"), (f"{C}!Total crashes", "Crashes"), (f"{C}!Crashes change", "Change"), (f"{K}!Deaths", "Deaths"), (f"{K}!Deaths change", "Change in deaths")]})
note(9, 3, 538, 260, "What stands out", "Pedestrians and motorcyclists are 27% of people hurt but 45% of deaths.", "Rural 60 mph roads have 12% of crashes and 31% of fatal crashes.", "Deaths rose to 1,711 in 2022 and were 1,538 in 2025, about the same as 2021.", "This box covers all years and areas.")

new_page("when", "When crashes happen and when they kill", "Late afternoon is the busiest time. The hours after midnight are the deadliest.")
heat(0, 12, 92, 296, "Fatal crashes per 1,000 crashes, by day and hour (brighter is deadlier)", "dim_date.weekday", f"{C}.crash_hour", FATAL, f"{C}!Heat colour", size=12.5)
chart(COL, 0, 5, 400, 398, "Number of crashes by hour", f"{C}.crash_hour", f"{C}!Total crashes", labels=False)
chart(AREA, 5, 4, 400, 398, "Fatal crashes per 1,000, by hour", f"{C}.crash_hour", FATAL, color=RED, labels=False)
chart(BAR, 9, 3, 400, 398, "Crashes by month", "dim_date.month_name", f"{C}!Total crashes", "+dim_date.month_name", color=VIOLET)

new_page("where", "Where crashes happen", "Cities have the most crashes. Per mile driven, the highest fatal rates are mostly in rural areas.")
axis = lambda a, b: [{"properties": {"show": OFF, "start": lit(f"{a}D"), "end": lit(f"{b}D"), "gridlineShow": OFF}}]
put("scatterChart", 0, 4, 92, 706, "Crashes in each 10 km square (brighter is more)", {"Category": ["dim_grid.grid_key"], "X": ["dim_grid!Km east"], "Y": ["dim_grid!Km north"]}, objects={
    "dataPoint": [{"properties": {"fill": fx(f"{C}!Map colour")}, "selector": EVERY}], "categoryAxis": axis(40, 680), "valueAxis": axis(0, 1220), "bubbles": [{"properties": {"bubbleSize": lit("-22L")}}], "legend": HIDE})
chart(BAR, 4, 4, 92, 330, "Crashes per billion vehicle miles", "dim_area.region", "fact_traffic!Crashes per billion miles", "-fact_traffic!Crashes per billion miles")
chart(BAR, 8, 4, 92, 330, "Fatal crashes per billion vehicle miles", "dim_area.region", "fact_traffic!Fatal crashes per billion miles", "-fact_traffic!Fatal crashes per billion miles", color=RED)
put("tableEx", 4, 8, 434, 364, "Every area, with rates per billion miles driven (small areas jump around a lot)", {"Values": [("dim_area.area", "Area"), ("dim_area.region", "Region"), (f"{C}!Total crashes", "Crashes"), (f"{C}!Fatal crashes", "Fatal"), ("fact_traffic!Traffic (billion miles)", "Miles (bn)"),
    ("fact_traffic!Crashes per billion miles", "Crashes per bn"), ("fact_traffic!Fatal crashes per billion miles", "Fatal per bn")]}, f"-{C}!Total crashes")

new_page("roads", "Roads and conditions", "Fast rural roads and unlit roads are the deadliest. Crashes in rain are about as deadly as in fine weather.")
chart(COL, 0, 4, 92, 346, "Fatal crashes per 1,000, by speed limit", "dim_road.speed_limit", FATAL, color=RED, categorical=True)
heat(4, 5, 92, 150, "Fatal per 1,000 crashes: speed limit and area", "dim_road.urban_rural", "dim_road.speed_limit", FATAL, f"{C}!Heat colour")
chart("hundredPercentStackedColumnChart", 4, 5, 254, 184, "Fatal crashes: rural and urban, by speed limit", "dim_road.speed_limit", f"{C}!Fatal crashes", legend="dim_road.urban_rural", labels=False, categorical=True)
donut(9, 3, 92, 346, "Fatal crashes, by light", "dim_conditions.light", f"{C}!Fatal crashes")
chart(BAR, 0, 4, 450, 348, "Fatal per 1,000 crashes, by light", "dim_conditions.light", f"{C}!Fatal per 1,000 (known light)", f"-{C}!Fatal per 1,000 (known light)", color=AMBER)
chart(BAR, 4, 4, 450, 348, "Fatal per 1,000 crashes, by weather", "dim_conditions.weather", f"{C}!Fatal per 1,000 (known conditions)", f"-{C}!Fatal per 1,000 (known conditions)", color=TEAL)
chart(BAR, 8, 4, 450, 348, "Fatal per 1,000, by junction (2021 to 2023)", "dim_road.junction", f"{C}!Fatal per 1,000 (2021 to 2023)", f"-{C}!Fatal per 1,000 (2021 to 2023)", color=VIOLET)

new_page("people", "Who gets hurt and who dies", "Older people, motorcyclists and pedestrians are far more likely to die once they are in a crash.")
chart(BAR, 0, 4, 92, 346, "Deaths per 1,000 people hurt", f"{K}.road_user", f"{K}!Deaths per 1,000 casualties", f"-{K}!Deaths per 1,000 casualties", color=RED)
chart("columnChart", 4, 5, 92, 346, "Deaths by age and sex", f"{K}.age_band", f"{K}!Deaths", legend=f"{K}.sex", labels=False)
donut(9, 3, 92, 346, "Deaths, by how they were travelling", f"{K}.road_group", f"{K}!Deaths")
chart(COL, 0, 6, 450, 348, "People hurt, by home area (1 = most deprived tenth, England)", f"{K}.deprivation_decile", f"{K}!Casualties in England by home area", color=VIOLET, categorical=True)
chart(AREA, 6, 6, 450, 348, "Deaths per 1,000 people hurt, by age", f"{K}.age_band", f"{K}!Deaths per 1,000 casualties", color=RED)

new_page("vehicles", "Vehicles and drivers", "Lorries are in few crashes, but the crashes they are in kill more often.")
chart(BAR, 0, 4, 92, 346, "Vehicles in crashes", f"{V}.vehicle_type", f"{V}!Total vehicles", f"-{V}!Total vehicles")
chart(BAR, 4, 4, 92, 346, "In a fatal crash, per 1,000 vehicles", f"{V}.vehicle_type", f"{V}!In a fatal crash, per 1,000 vehicles", f"-{V}!In a fatal crash, per 1,000 vehicles", color=RED)
chart(COL, 8, 4, 92, 346, "In a fatal crash, per 1,000 drivers, by age", f"{V}.driver_age_band", f"{V}!Per 1,000 drivers (known age)", color=AMBER)
put("treemap", 0, 8, 450, 348, "What vehicles in fatal crashes were doing", {"Group": [f"{V}.manoeuvre"], "Values": [f"{V}!Vehicles in fatal crashes"]}, objects={"legend": HIDE, "labels": [{"properties": {"show": ON}}], "categoryLabels": [{"properties": {"show": ON}}]})
chart(BAR, 8, 4, 450, 348, "In a fatal crash, per 1,000, by vehicle age", f"{V}.vehicle_age_band", f"{V}!Per 1,000 (known vehicle age)", f"+{V}.vehicle_age_band", color=TEAL)

new_page("wales", "Did 20 mph work in Wales?", "On 17 September 2023 the default limit on built-up roads in Wales went from 30 to 20 mph. England kept 30.", slicers=False)
stat(0, 4, 92, 96, "-21.4%", "Wales: crashes on 20 and 30 mph roads, first year", TEAL)
stat(4, 4, 92, 96, "-3.9%", "England: same roads, same year", BLUE)
stat(8, 4, 92, 96, "About 18% fewer", "than England's trend suggests (95% range: 12% to 24%)", RED)
chart(LINE, 0, 6, 200, 320, "20 and 30 mph roads: crashes in last 12 months (100 = before the change)", "wales_20mph.month_start", "wales_20mph!Index, 20 and 30 mph roads", legend="wales_20mph.nation", labels=False)
chart(LINE, 6, 6, 200, 320, "Faster roads: crashes in last 12 months (100 = before the change)", "wales_20mph.month_start", "wales_20mph!Index, faster roads", legend="wales_20mph.nation", labels=False)
chart(COL, 0, 8, 532, 266, "Wales: crashes each month on 20 and 30 mph roads", "wales_20mph.month_start", "wales_20mph!Wales crashes, 20 and 30 mph roads", labels=False, color=RED)
note(8, 4, 532, 266, "How sure is this?", "On faster roads Wales fell 2.9% and England 2.0%, so the drop is specific to the slower roads.", "This is strong evidence but not proof. Traffic or crash reporting may have changed too.")

new_page("risk", "What makes a crash deadly, other things equal", "A logistic regression on every crash. It separates factors that usually come together, like night, speed and rural roads.", slicers=False)
chart(BAR, 0, 7, 92, 706, "Odds that a crash is fatal (1 = no difference, 2 = double the odds)", "risk_factors.factor", "risk_factors!Odds compared", "-risk_factors!Odds compared", colors=fx("risk_factors!Risk colour"))
note(7, 5, 92, 262, "How to read this", "Red raises the odds that a crash is fatal, blue lowers them, grey shows no clear difference.", "A crash on a 60 mph road has 3.8 times the odds of being fatal of one on a 30 mph road with the same light, weather, people and vehicles.",
     "Fog looks deadly on its own (28 per 1,000), but not once speed and road type are counted.", "The model can't say how likely a crash is to happen.")
put("tableEx", 7, 5, 366, 432, "The numbers behind the chart", {"Values": [("risk_factors.factor", "Factor"), ("risk_factors.compared_with", "Compared with"), ("risk_factors!Odds compared", "Odds"), ("risk_factors!Low (95%)", "Low"), ("risk_factors!High (95%)", "High")]}, "-risk_factors!Odds compared", NOTOTAL)

new_page("cleaning", "How the data was cleaned", "Gaps were filled only where other records give good evidence. Everything else stays marked as unknown.", slicers=False)
stat(0, 3, 92, 96, "11,075", "weather and road surface gaps filled", BLUE)
stat(3, 3, 92, 96, "92%", "of weather right when tested", TEAL)
stat(6, 3, 92, 96, "94%", "of road surfaces right when tested", AMBER)
stat(9, 3, 92, 96, "None", "of the missing ages or sexes were guessed", RED)
chart(BAR, 0, 5, 200, 598, "Missing values before and after cleaning (% of rows)", "cleaning_log.field", [("cleaning_log!Missing before %", "Before"), ("cleaning_log!Missing after %", "After")], "-cleaning_log!Missing before %")
put("tableEx", 5, 7, 200, 310, "What was done to each field", {"Values": [("cleaning_log.field", "Field"), ("cleaning_log!Gaps before", "Missing before"), ("cleaning_log!Still missing", "Still missing"), ("cleaning_log.method", "How it was handled")]}, "-cleaning_log!Gaps before", NOTOTAL)
put("tableEx", 5, 4, 522, 276, "Testing the weather and road surface rule", {"Values": [("fill_test.field", "Field"), ("fill_test.actual", "Recorded value"), ("fill_test!Crashes tested", "Tested"), ("fill_test!Correct %", "Correct %")]}, None, NOTOTAL)
note(9, 3, 522, 276, "How good is it?", "The rule was tested on crashes where the answer was already known.", "Most days are fine and dry, so part of that is easy. It almost never spots fog.")
w(f"{r}/definition/pages/pages.json", {"$schema": S+"item/report/definition/pagesMetadata/1.0.0/schema.json", "pageOrder": PAGES, "activePageName": PAGES[0]})
