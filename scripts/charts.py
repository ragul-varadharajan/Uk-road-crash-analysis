"""Draws the README charts from the database."""
import pathlib, duckdb, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
root = pathlib.Path(__file__).resolve().parents[1]; img = root / "images"; img.mkdir(exist_ok=True)
q = duckdb.connect(str(root / "rs.duckdb"), read_only=True).execute
BLUE, RED, INK, MUTED = "#257DE0", "#C8322F", "#1F2937", "#5B6472"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.edgecolor": "#C9CED6", "axes.labelcolor": MUTED, "xtick.color": INK, "ytick.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left"})
def save(f, name): f.savefig(img / name, dpi=160, bbox_inches="tight", facecolor="white"); plt.close(f)

g = q("SELECT km_east, km_north, COUNT(*) n FROM fact_collision JOIN dim_grid USING (grid_key) GROUP BY 1, 2").df()
f, a = plt.subplots(figsize=(5.4, 9))
cuts = [(0, 20, "#C9DDF6", "Under 20"), (20, 100, "#93BDEE", "20 to 99"), (100, 400, "#4F93E0", "100 to 399"), (400, 1500, "#1F62B5", "400 to 1,499"), (1500, 1e9, "#0B2F63", "1,500 or more")]
for lo, hi, c, l in cuts:
    d = g[(g.n >= lo) & (g.n < hi)]; a.scatter(d.km_east, d.km_north, s=13, marker="s", c=c, label=l, linewidths=0)
a.set_aspect("equal"); a.axis("off"); a.legend(title="Crashes, 2021 to 2025", frameon=False, loc="upper left", bbox_to_anchor=(0.72, 0.97), fontsize=9); a.set_title("Injury crashes in each 10 km square"); save(f, "map.png")

h = q("SELECT ISODOW(crash_date) d, crash_hour h, 1000.0 * AVG((severity = 1)::INT) r FROM fact_collision GROUP BY 1, 2").df().pivot(index="d", columns="h", values="r")
f, a = plt.subplots(figsize=(11, 3.4)); im = a.imshow(h, cmap="Reds", aspect="auto")
a.set_yticks(range(7), ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]); a.set_xticks(range(24)); a.set_xlabel("Hour of the day"); a.spines[:].set_visible(False)
for i in range(7):
    for j in range(24): a.text(j, i, f"{h.iloc[i, j]:.0f}", ha="center", va="center", fontsize=8, color="white" if h.iloc[i, j] > h.values.max() * .55 else INK)
a.set_title("Fatal crashes per 1,000 crashes, by day and hour"); save(f, "hours.png")

d = pd.read_csv(root / "data/model/risk_factors.csv").sort_values("odds_ratio")
f, a = plt.subplots(figsize=(8.5, 6.6)); c = [RED if l > 1 else BLUE if h < 1 else "#8A94A3" for l, h in zip(d.low_95, d.high_95)]
a.axvline(1, color="#8A94A3", lw=1); a.hlines(d.factor, d.low_95, d.high_95, color=c, lw=2); a.scatter(d.odds_ratio, d.factor, c=c, s=45, zorder=3)
for y, (o, h) in enumerate(zip(d.odds_ratio, d.high_95)): a.text(h * 1.04, y, f"{o:.2f}", va="center", fontsize=9)
a.set_xscale("log"); a.set_xticks([.5, 1, 2, 4], ["0.5", "1", "2", "4"]); a.minorticks_off(); a.set_xlim(.4, 6.5); a.set_xlabel("Odds ratio with 95% range (1 = no difference)")
a.set_title("What raises the odds that a crash is fatal, other things equal"); save(f, "risk.png")

d = q("SELECT * FROM wales_20mph ORDER BY month_start").df()
f, axs = plt.subplots(1, 2, figsize=(11, 3.9), sharey=True)
for a, road in zip(axs, ["20 and 30 mph roads", "Faster roads"]):
    for n, c in (("Wales", RED), ("England", BLUE)):
        s = d[(d.nation == n) & (d.roads == road)]; a.plot(s.month_start, s.crash_index, color=c, lw=2, label=n)
    a.axvline(pd.Timestamp("2023-09-17"), color=MUTED, lw=1, ls="--"); a.set_title(road); a.grid(axis="y", color="#E6E9EE"); a.set_axisbelow(True); a.xaxis.set_major_locator(mdates.YearLocator()); a.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
axs[0].text(pd.Timestamp("2023-10-05"), 72, "20 mph starts", fontsize=9, color=MUTED); axs[0].set_ylim(70, 112); axs[0].set_ylabel("Crashes in last 12 months\n(100 = just before the change)"); axs[0].legend(frameon=False)
save(f, "wales.png")

d = q("SELECT road_user, 100.0 * COUNT(*) / SUM(COUNT(*)) OVER () c, 100.0 * COUNT(*) FILTER (severity = 1) / SUM(COUNT(*) FILTER (severity = 1)) OVER () k FROM fact_casualty GROUP BY 1 ORDER BY k").df()
f, a = plt.subplots(figsize=(8.5, 4.6)); y = range(len(d))
a.barh([i + .2 for i in y], d.c, .37, color=BLUE, label="Share of people hurt"); a.barh([i - .2 for i in y], d.k, .37, color=RED, label="Share of deaths")
for i in y: a.text(d.c[i] + .5, i + .2, f"{d.c[i]:.1f}%", va="center", fontsize=8); a.text(d.k[i] + .5, i - .2, f"{d.k[i]:.1f}%", va="center", fontsize=8)
a.set_yticks(y, d.road_user); a.xaxis.set_visible(False); a.spines["bottom"].set_visible(False); a.legend(frameon=False, loc="lower right"); a.set_title("Who gets hurt and who dies"); save(f, "road_users.png")
