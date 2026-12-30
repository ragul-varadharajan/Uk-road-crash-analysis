"""Runs the whole project: load, clean, model, check, analyse, export. Run scripts/download.py first."""
import gzip, os, pathlib, duckdb
root = pathlib.Path(__file__).resolve().parents[1]; os.chdir(root)
db = duckdb.connect("rs.duckdb")
sql = lambda name: pathlib.Path(f"sql/{name}.sql").read_text()
for step in ("01_load", "02_profile", "03_clean_collision", "04_clean_people_vehicles", "05_model", "08_cleaning_log"):
    db.execute(sql(step)); print("done", step)

checks = db.execute(sql("07_checks")).df(); print("\n", checks.to_string(index=False))
if checks.problems.sum(): raise SystemExit("A check failed, so nothing was exported.")

results = []
for block in sql("06_analysis").split(";"):
    title = next((l[3:] for l in block.splitlines() if l.startswith("-- Q")), None)
    if title: results.append(f"## {title}\n\n```\n{db.execute(block).df().to_string(index=False)}\n```\n")
pathlib.Path("RESULTS.md").write_text("# Query results\n\nWritten by `scripts/build.py` from `sql/06_analysis.sql`.\n\n" + "\n".join(results))

out = pathlib.Path("data/model"); out.mkdir(parents=True, exist_ok=True)
for t in ("fact_collision", "fact_casualty", "fact_vehicle"):
    csv = db.execute(f"SELECT * FROM {t} ORDER BY collision_id").df().to_csv(index=False, lineterminator="\n")
    with open(out / f"{t}.csv.gz", "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as g: g.write(csv.encode())
for t in ("dim_area", "dim_road", "dim_conditions", "dim_grid", "dim_date", "fact_traffic", "wales_20mph", "cleaning_log", "fill_test"):
    cols = "field, COALESCE(actual, 'All tested') AS actual, tested, pct_right" if t == "fill_test" else "*"
    db.execute(f"SELECT {cols} FROM {t} ORDER BY ALL").df().to_csv(out / f"{t}.csv", index=False)
print("exported to data/model")
